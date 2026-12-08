"""Experimental D: preserve baseline decisions; bounded evidence selection and verification."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

from .benchmark import write_report
from .chunks import Chunk, split_text
from .core import MatchRequest, compile_questions
from .evidence_probe import MAX_CANDIDATES, source_passages
from .generative import ChatDecisionBackend, MAX_BATCH, unique
from .generative_benchmark import run as run_baseline

METHODS=("selection","boolean","adaptive")
SCOPES=("positive-windows","all-windows")


def selection_signals(reply,baseline_matches,passage_count):
    """Suspicion only: agreement and repeated selections are not semantic proof."""
    signals=[]
    if not any(reply.values()) and any(baseline_matches.values()):
        signals.append("all_empty_with_positive_baseline")
    counts=Counter(tuple(sorted(ids)) for ids in reply.values() if ids)
    if any(n>=2 for n in counts.values()):
        signals.append("repeated_nonempty_selection")
    if any(len(ids)*2>passage_count for ids in reply.values()):
        signals.append("broad_selection")
    if any(bool(reply[k])!=baseline_matches[k] for k in reply):
        signals.append("baseline_selection_disagreement")
    return signals


class Budget:
    def __init__(self,limit,progress=None):
        self.limit=limit
        self.calls=[]
        self.progress=progress

    @property
    def remaining(self):
        return self.limit-len(self.calls)

    def call(self,stage,fn,*,size,detail):
        if not self.remaining:
            return None,"budget_exhausted"
        started=perf_counter()
        if self.progress:
            self.progress(len(self.calls)+1,self.limit,stage,size)
        try:
            values,metrics=fn()
            record={**metrics,"stage":stage,"status":"completed","targets":size,**detail}
        except Exception as exc:
            # Count even failed HTTP/response validation attempts. Do not log upstream bodies.
            self.calls.append({"stage":stage,"status":"failed","targets":size,"usage":None,
                               "error_type":type(exc).__name__,"elapsed_seconds":perf_counter()-started,**detail})
            return None,"failed"
        self.calls.append(record)
        return values,"completed"


def _selection(backend,passages,questions,baseline,budget,*,adaptive,depth,detail):
    def invoke():
        values,metrics=backend.select_passages(passages,questions)
        if (not isinstance(values,dict) or set(values)!=set(questions)
                or any(not isinstance(ids,list) or any(not isinstance(pid,str) or pid not in passages for pid in ids)
                       or len(ids)!=len(set(ids)) for ids in values.values())):
            raise ValueError("invalid selection response")
        return values,metrics
    reply,status=budget.call("selection",invoke,size=len(questions),detail=detail)
    if status!="completed":
        return {k:{"selection_status":status,"selected_passage_ids":[],"selection_signals":[]} for k in questions}
    signals=selection_signals(reply,baseline,len(passages))
    record=budget.calls[-1]
    record["signals"]=signals
    if adaptive and signals and depth>0 and len(questions)>1 and budget.remaining>=2:
        record["superseded_by_split"]=True
        keys=list(questions)
        middle=len(keys)//2
        result={}
        # The global budget is authoritative; a later branch may be explicitly skipped.
        for subset in (keys[:middle],keys[middle:]):
            result.update(_selection(backend,passages,{k:questions[k] for k in subset},
                {k:baseline[k] for k in subset},budget,adaptive=True,depth=depth-1,detail=detail))
        return result
    record["superseded_by_split"]=False
    return {k:{"selection_status":"completed","selected_passage_ids":reply[k],
               "selection_signals":signals} for k in questions}


def _verify(backend,passages,question,targets,budget,batch,detail):
    checked={}
    failed=False
    for i in range(0,len(targets),batch):
        ids=targets[i:i+batch]
        def invoke():
            values,metrics=backend.verify_passages(passages,question,ids)
            if (not isinstance(values,dict) or set(values)!=set(ids)
                    or any(type(v) is not bool for v in values.values())):
                raise ValueError("invalid boolean verification response")
            return values,metrics
        reply,status=budget.call("verification",invoke,size=len(ids),detail=detail)
        if status=="completed":
            checked.update(reply)
        elif status=="budget_exhausted":
            break
        else:
            failed=True
    return checked,failed


def run(req,backend,*,method="adaptive",scope="positive-windows",evidence_batch=5,
        verify_batch=5,max_evidence_calls=256,max_split_depth=2,progress=None):
    if method not in METHODS or scope not in SCOPES:
        raise ValueError("invalid experimental method or scope")
    for name,value,lo,hi in (("evidence_batch",evidence_batch,1,MAX_BATCH),
                              ("verify_batch",verify_batch,1,MAX_BATCH),
                              ("max_evidence_calls",max_evidence_calls,1,1000),
                              ("max_split_depth",max_split_depth,0,4)):
        if type(value) is not int or not lo<=value<=hi:
            raise ValueError(f"invalid {name}")
    if req.question_batch>MAX_BATCH or req.batch_payload_budget_bytes is not None or req.recovery_question_budget:
        raise ValueError("unsupported native batch/recovery settings")
    rows=compile_questions(req.requirements,req.question_language)
    questions={qid:q for qid,_,_,q in rows}
    keys=list(questions)
    planned=[]
    for doc in req.documents:
        windows=split_text(doc.text,req.chunk_chars,req.chunk_overlap) if req.document_mode=="chunked" else [Chunk(0,len(doc.text),doc.text)]
        parts=[]
        for w in windows:
            spans=source_passages(w.text)
            if not 1<=len(spans)<=MAX_CANDIDATES:
                raise ValueError("categorical evidence requires 1..25 passages per window")
            parts.append((w,{f"p{i+1:02d}":p for i,p in enumerate(spans)}))
        planned.append(parts)
    started=perf_counter()
    if progress:
        progress(0,max_evidence_calls,"baseline",len(keys)*sum(map(len,planned)))
    report=run_baseline(req,backend,baseline_only=True)
    budget=Budget(max_evidence_calls,progress)
    incomplete_pairs=failed_pairs=0
    planned_windows=completed_windows=skipped_windows=0
    for doc,parts,result in zip(req.documents,planned,report["results"]):
        decisions=dict(zip(keys,result["decisions"]))
        candidates={k:{} for k in keys}
        observations={k:[] for k in keys}
        for wi,(w,spans) in enumerate(parts):
            passages={k:p.text for k,p in spans.items()}
            baseline={k:decisions[k]["window_decisions"][wi]["match"] for k in keys}
            eligible=[k for k in keys if scope=="all-windows" or baseline[k]]
            planned_windows+=len(eligible)
            selected={}
            detail={"document_id":doc.id,"window_start":w.start,"window_end":w.end}
            if method!="boolean":
                for i in range(0,len(eligible),evidence_batch):
                    ks=eligible[i:i+evidence_batch]
                    selected.update(_selection(backend,passages,{k:questions[k] for k in ks},
                        {k:baseline[k] for k in ks},budget,adaptive=method=="adaptive",
                        depth=max_split_depth,detail=detail))
            for k in keys:
                obs={**detail,"baseline_match":baseline[k],"passages_presented":len(spans),
                     "selection_status":"not_requested","selection_signals":[],"selected_passage_ids":[],
                     "verified_passages":{},"verification_scope":"none"}
                if k not in eligible:
                    obs["status"]="outside_scope"
                    skipped_windows+=1
                    observations[k].append(obs)
                    continue
                if method!="boolean":
                    obs.update(selected[k])
                ids=obs["selected_passage_ids"]
                found=[]
                if method!="boolean" and obs["selection_status"]!="completed":
                    obs["status"]=obs["selection_status"]
                elif method=="selection":
                    found=ids
                    obs["status"]="completed"
                else:
                    targets=list(spans) if method=="boolean" or (not ids and baseline[k]) else list(ids)
                    obs["verification_scope"]="all_passages" if set(targets)==set(spans) else "selected_only" if targets else "none"
                    obs["verification_targets"]=targets
                    checked,failed=_verify(backend,passages,questions[k],targets,budget,verify_batch,{**detail,"question_id":k})
                    obs["verified_passages"]=checked
                    found=[pid for pid in targets if checked.get(pid) is True]
                    obs["status"]="failed" if failed else "completed" if len(checked)==len(targets) else "budget_exhausted"
                if obs["status"]=="completed":
                    completed_windows+=1
                obs["evidence_passage_ids"]=found
                observations[k].append(obs)
                for pid in found:
                    p=spans[pid]
                    lo,hi=w.start+p.start,w.start+p.end
                    candidates[k][lo,hi]={"passage_id":pid,"char_start":lo,"char_end":hi,
                        "text":doc.text[lo:hi],"score":None,"score_semantics":"unavailable_categorical"}
        for k in keys:
            obs=observations[k]
            failed=any(x["status"]=="failed" for x in obs)
            incomplete=any(x["status"] in ("failed","budget_exhausted") for x in obs)
            failed_pairs+=int(failed)
            incomplete_pairs+=int(incomplete)
            found=[v for _,v in sorted(candidates[k].items())]
            decisions[k]["passage_evidence"]={
                "status":"incomplete" if incomplete else "candidate_found" if found else "unresolved" if any(x["status"]=="completed" for x in obs) else "not_requested",
                "coverage":"incomplete" if incomplete else scope,
                "evidence_method":method,"window_results":obs,"evidence_candidates":found}
    calls=[{**c,"stage":"baseline","status":"completed"} for c in report["call_metrics"]]+budget.calls
    usages=[c["usage"] for c in calls if c["usage"] is not None]
    report.update(strategy="D",evidence_mode="categorical_"+method,evidence_scope=scope,
        evidence_batch=evidence_batch,verify_batch=verify_batch,max_evidence_calls=max_evidence_calls,
        max_split_depth=max_split_depth,baseline_requests=report["requests"],requests=len(calls),
        evidence_requests_attempted=len(budget.calls),
        evidence_requests_failed=sum(c["status"]=="failed" for c in budget.calls),
        evidence_failed_pairs=failed_pairs,evidence_incomplete_pairs=incomplete_pairs,
        evidence_window_pairs_planned=planned_windows,evidence_window_pairs_completed=completed_windows,
        evidence_window_pairs_outside_scope=skipped_windows,
        selection_requirements_attempted=sum(c["targets"] for c in budget.calls if c["stage"]=="selection"),
        verification_passages_attempted=sum(c["targets"] for c in budget.calls if c["stage"]=="verification"),
        evidence_split_calls=sum(c.get("superseded_by_split",False) for c in budget.calls),
        evidence_signal_calls=sum(bool(c.get("signals")) for c in budget.calls),
        elapsed_seconds=perf_counter()-started,call_metrics=calls,
        model_usage={"reported_calls":len(usages),"unknown_calls":len(calls)-len(usages),
                     **{k:sum(u[k] for u in usages) if usages else None
                        for k in ("prompt_tokens","completion_tokens","total_tokens")}},
        limitations=["original boolean baseline unchanged; no evidence-driven promotion or rejection",
                     "selected-only verification does not cover unselected passages",
                     "positive-windows omits baseline-negative windows; not a recall guarantee",
                     "signals are heuristic, not proof of semantic failure",
                     "failed/budget-exhausted windows remain incomplete; no silent retry of failed requests",
                     "categorical evidence is a model judgment, not verified facts or native probability"])
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--base-url",default="http://127.0.0.1:10100/inference/v1")
    p.add_argument("--model",required=True)
    p.add_argument("--method",choices=METHODS,default="adaptive")
    p.add_argument("--scope",choices=SCOPES,default="positive-windows")
    p.add_argument("--evidence-batch",type=int,default=5)
    p.add_argument("--verify-batch",type=int,default=5)
    p.add_argument("--max-evidence-calls",type=int,default=256)
    p.add_argument("--max-split-depth",type=int,default=2)
    args=p.parse_args()
    raw=args.input.read_bytes()
    req=MatchRequest.model_validate(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique))
    b=ChatDecisionBackend(args.base_url,args.model)
    try:
        report=run(req,b,method=args.method,scope=args.scope,evidence_batch=args.evidence_batch,
                   verify_batch=args.verify_batch,max_evidence_calls=args.max_evidence_calls,
                   max_split_depth=args.max_split_depth,
                   progress=lambda n,cap,stage,size:print(f"[D] {stage} {n}/{cap} targets={size}",file=sys.stderr,flush=True))
    finally:
        b.close()
    report["input_sha256"]=hashlib.sha256(raw).hexdigest()
    write_report(args.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("results","call_metrics")},ensure_ascii=False,indent=2))
    if report["evidence_incomplete_pairs"]:
        raise SystemExit(2)


if __name__=="__main__":
    main()
