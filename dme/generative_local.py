"""Experimental E: recheck existing D candidates with isolated target context."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path
from time import perf_counter

from .benchmark import write_report
from .chunks import Chunk, split_text
from .core import MatchRequest, compile_questions
from .evidence_probe import source_passages
from .generative import ChatDecisionBackend, unique
from .generative_adaptive import Budget

LOCAL_MODES=("fixed","adaptive")


def local_context(text,start,end,radius):
    return {"target":text[start:end],"before":text[max(0,start-radius):start],
            "after":text[end:end+radius]}


def verdict(value):
    if (not isinstance(value,dict) or set(value)!={"topic","support"} or
            any(v not in ("yes","no","uncertain") for v in value.values())):
        raise ValueError("invalid local evidence judgment")
    if "no" in value.values():
        return "rejected"
    if value["topic"]==value["support"]=="yes":
        return "accepted"
    return "uncertain"


def _usage(calls):
    observed=[]
    for c in calls:
        u=c.get("usage")
        if u is None:
            continue
        if (not isinstance(u,dict) or set(u)!={"prompt_tokens","completion_tokens","total_tokens"}
                or any(type(v) is not int or not 0<=v<=2**63-1 for v in u.values())
                or u["prompt_tokens"]+u["completion_tokens"]!=u["total_tokens"]):
            raise ValueError("invalid source call usage")
        observed.append(u)
    return {"reported_calls":len(observed),"unknown_calls":len(calls)-len(observed),
            **{k:sum(u[k] for u in observed) if observed else None
               for k in ("prompt_tokens","completion_tokens","total_tokens")}}


def _validate_source(req,source,model,input_sha256):
    if (source.get("strategy")!="D" or source.get("evidence_mode") not in ("categorical_boolean","categorical_adaptive")
            or source.get("requested_model")!=model or source.get("input_sha256")!=input_sha256
            or source.get("evidence_incomplete_pairs")!=0 or source.get("evidence_requests_failed")!=0):
        raise ValueError("requires matching input fingerprint, model and completed D boolean/adaptive result")
    if source.get("evidence_scope") not in ("positive-windows","all-windows"):
        raise ValueError("unknown source scope")
    rows=compile_questions(req.requirements,req.question_language)
    keys=[(r.id,a.id) for _,r,a,_ in rows]
    results=source.get("results")
    if (not isinstance(results,list) or len(results)!=len(req.documents)
            or source.get("pairs")!=len(keys)*len(req.documents)
            or source.get("question_batch")!=req.question_batch
            or source.get("question_language")!=req.question_language
            or source.get("document_mode")!=req.document_mode):
        raise ValueError("source request mismatch")
    plan=[]
    for doc,result in zip(req.documents,results):
        windows=split_text(doc.text,req.chunk_chars,req.chunk_overlap) if req.document_mode=="chunked" else [Chunk(0,len(doc.text),doc.text)]
        decisions=result["decisions"]
        if (result["document_id"]!=doc.id or result.get("window_count")!=len(windows)
                or [(d["requirement_id"],d["aspect_id"]) for d in decisions]!=keys):
            raise ValueError("source decision universe mismatch")
        allowed={(w.start+p.start,w.start+p.end) for w in windows for p in source_passages(w.text)}
        matched=set()
        for d in decisions:
            observed=d["window_decisions"]
            if (len(observed)!=len(windows) or any(
                    type(v["match"]) is not bool or (v["char_start"],v["char_end"])!=(w.start,w.end)
                    for v,w in zip(observed,windows))):
                raise ValueError("source window mismatch")
            status="relevant" if any(v["match"] for v in observed) else "not_relevant" if len(windows)==1 else "uncertain"
            if d.get("status")!=status or d.get("score") is not None:
                raise ValueError("source classification mismatch")
            if status=="relevant":
                matched.add(d["requirement_id"])
            block=d["passage_evidence"]
            candidates=block["evidence_candidates"]
            if block.get("status") not in ("candidate_found","unresolved","not_requested") or bool(candidates)!=(block.get("status")=="candidate_found"):
                raise ValueError("source evidence status mismatch")
            seen=set()
            for c in candidates:
                a,b=c["char_start"],c["char_end"]
                if (type(a) is not int or type(b) is not int or (a,b) not in allowed
                        or (a,b) in seen or c["text"]!=doc.text[a:b] or b-a>8000 or c.get("score") is not None):
                    raise ValueError("invalid source candidate")
                seen.add((a,b))
        if set(result["matched_requirements"])!=matched:
            raise ValueError("source matched requirements mismatch")
        plan.append((doc,rows))
    calls=source.get("call_metrics")
    elapsed=source.get("elapsed_seconds")
    if (not isinstance(calls,list) or not calls or len(calls)!=source.get("requests")
            or any(c.get("status")!="completed" for c in calls)
            or type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<0):
        raise ValueError("invalid source cost")
    _usage(calls)
    return plan


def _review(backend,text,question,candidates,budget,*,mode,batch,radius,max_radius,detail):
    history={k:[] for k in candidates}
    states={k:"not_attempted" for k in candidates}
    active=list(candidates)
    current=radius
    while active:
        retry=[]
        for i in range(0,len(active),batch):
            keys=active[i:i+batch]
            targets={k:local_context(text,candidates[k]["char_start"],candidates[k]["char_end"],current) for k in keys}
            def invoke():
                values,metrics=backend.verify_local(question,targets)
                if not isinstance(values,dict) or set(values)!=set(keys):
                    raise ValueError("local judgment IDs mismatch")
                for v in values.values():
                    verdict(v)
                return values,metrics
            reply,status=budget.call("local_review",invoke,size=len(keys),detail={**detail,"context_radius":current,
                "target_ids":keys,"target_chars":sum(len(v["target"]) for v in targets.values()),
                "context_chars":sum(len(v["before"])+len(v["after"]) for v in targets.values())})
            for k in keys:
                if status!="completed":
                    # Never accept an unresolved or unobserved target. Preserve earlier observations.
                    states[k]="failed" if status=="failed" else "budget_exhausted"
                    history[k].append({"radius":current,"status":status})
                    continue
                value=reply[k]
                state=verdict(value)
                history[k].append({"radius":current,"status":"completed",**value,"verdict":state})
                states[k]=state
                if state=="uncertain" and mode=="adaptive" and current<max_radius:
                    retry.append(k)
        active=retry
        if active:
            current=min(max_radius,max(1,current*2))
    return states,history


def run(req,backend,source,*,input_sha256,mode="adaptive",batch=3,radius=160,
        max_radius=640,max_local_calls=256,progress=None):
    if mode not in LOCAL_MODES:
        raise ValueError("invalid local review mode")
    for name,value,lo,hi in (("batch",batch,1,5),("radius",radius,0,1000),
                              ("max_radius",max_radius,0,1000),("max_local_calls",max_local_calls,1,1000)):
        if type(value) is not int or not lo<=value<=hi:
            raise ValueError(f"invalid {name}")
    if radius>max_radius:
        raise ValueError("initial radius exceeds maximum")
    plan=_validate_source(req,source,backend.model,input_sha256)
    report=copy.deepcopy(source)
    budget=Budget(max_local_calls,progress)
    started=perf_counter()
    totals={k:0 for k in ("accepted","rejected","uncertain","failed","budget_exhausted","not_attempted")}
    incomplete_pairs=failed_pairs=0
    for (doc,rows),result in zip(plan,report["results"]):
        for (qid,_,_,question),d in zip(rows,result["decisions"]):
            prior=d["passage_evidence"]
            candidates={f"t{i+1:03d}":c for i,c in enumerate(prior["evidence_candidates"])}
            states,history=_review(backend,doc.text,question,candidates,budget,mode=mode,batch=batch,
                radius=radius,max_radius=max_radius,detail={"document_id":doc.id,"question_id":qid})
            for state in states.values():
                totals[state]+=1
            accepted=[c for k,c in candidates.items() if states[k]=="accepted"]
            incomplete=any(s in ("failed","budget_exhausted","not_attempted") for s in states.values())
            failed=any(s=="failed" for s in states.values())
            incomplete_pairs+=int(incomplete)
            failed_pairs+=int(failed)
            d["source_passage_evidence"]=prior
            d["passage_evidence"]={"status":"incomplete" if incomplete else "candidate_found" if accepted else
                "unresolved" if prior["status"]!="not_requested" else "not_requested",
                "coverage":"incomplete" if incomplete else "candidate_refinement_only",
                "evidence_method":"local_scope_and_support",
                "evidence_candidates":accepted,
                "local_review":[{"target_id":k,"char_start":c["char_start"],"char_end":c["char_end"],
                    "verdict":states[k],"observations":history[k]} for k,c in candidates.items()]}
    local_elapsed=perf_counter()-started
    calls=[{**c,"pipeline_stage":"source_D"} for c in source["call_metrics"]]+[
        {**c,"pipeline_stage":"local_E"} for c in budget.calls]
    report.update(strategy="E",evidence_mode="categorical_local",local_mode=mode,local_batch=batch,
        local_radius=radius,local_max_radius=max_radius,max_local_calls=max_local_calls,
        source_strategy=source["strategy"],source_evidence_mode=source["evidence_mode"],
        source_cost={"requests":source["requests"],"elapsed_seconds":source["elapsed_seconds"],
                     "model_usage":_usage(source["call_metrics"])},
        local_cost={"requests":len(budget.calls),"elapsed_seconds":local_elapsed,"model_usage":_usage(budget.calls)},
        local_candidate_counts=totals,local_source_candidates=sum(totals.values()),
        local_expanded_requests=sum(c["context_radius"]>radius for c in budget.calls),
        requests=len(calls),elapsed_seconds=source["elapsed_seconds"]+local_elapsed,
        evidence_requests_attempted=source["evidence_requests_attempted"]+len(budget.calls),
        evidence_requests_failed=sum(c["status"]=="failed" for c in budget.calls),
        evidence_failed_pairs=failed_pairs,evidence_incomplete_pairs=incomplete_pairs,
        model_usage=_usage(calls),call_metrics=calls,
        limitations=["D baseline decisions unchanged; no classification promotion",
                     "only previously delivered D candidate spans are reviewed; cannot recover missing spans",
                     "candidate acceptance requires topic=yes and support=yes; uncertainty expands only within explicit budget",
                     "scope and support are model judgments, not verified facts or native probabilities",
                     "failed or budget-exhausted targets never accepted; uncertainty separately reported",
                     "pipeline totals add two separately measured runs; local_cost is incremental actual elapsed"])
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--base-url",default="http://127.0.0.1:10100/inference/v1")
    p.add_argument("--model",required=True)
    p.add_argument("--mode",choices=LOCAL_MODES,default="adaptive")
    p.add_argument("--batch",type=int,default=3)
    p.add_argument("--radius",type=int,default=160)
    p.add_argument("--max-radius",type=int,default=640)
    p.add_argument("--max-local-calls",type=int,default=256)
    args=p.parse_args()
    if args.out.resolve() in (args.input.resolve(),args.source.resolve()):
        p.error("output must differ from input and source")
    raw=args.input.read_bytes()
    source_raw=args.source.read_bytes()
    req=MatchRequest.model_validate(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique))
    source=json.loads(source_raw.decode("utf-8-sig"),object_pairs_hook=unique)
    b=ChatDecisionBackend(args.base_url,args.model)
    try:
        report=run(req,b,source,input_sha256=hashlib.sha256(raw).hexdigest(),mode=args.mode,
                   batch=args.batch,radius=args.radius,max_radius=args.max_radius,max_local_calls=args.max_local_calls,
                   progress=lambda n,cap,stage,size:print(f"[E] {stage} {n}/{cap} targets={size}",file=sys.stderr,flush=True))
    finally:
        b.close()
    report["source_result_sha256"]=hashlib.sha256(source_raw).hexdigest()
    write_report(args.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("results","call_metrics")},ensure_ascii=False,indent=2))
    if report["evidence_incomplete_pairs"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()
