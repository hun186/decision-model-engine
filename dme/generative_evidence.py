"""Experimental B/C paths over identical source windows, no native score fabrication."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from .benchmark import write_report
from .chunks import Chunk, split_text
from .core import MatchRequest, compile_questions
from .evidence_probe import source_passages, MAX_CANDIDATES
from .generative import ChatDecisionBackend, MAX_BATCH, unique
from .generative_benchmark import run as run_baseline


def run(req,backend,*,strategy):
    if strategy not in ("two-stage","joint"):
        raise ValueError("unknown categorical evidence strategy")
    if req.question_batch>MAX_BATCH or req.batch_payload_budget_bytes is not None:
        raise ValueError("unsupported categorical batch configuration")
    if req.recovery_question_budget:
        raise ValueError("categorical recovery is not implemented")
    rows=compile_questions(req.requirements,req.question_language)
    questions={qid:q for qid,_,_,q in rows}
    keys=list(questions)
    # Plan every window before inference. No truncation or hidden narrowing.
    planned=[]
    for doc in req.documents:
        windows=(split_text(doc.text,req.chunk_chars,req.chunk_overlap)
                 if req.document_mode=="chunked" else [Chunk(0,len(doc.text),doc.text)])
        parts=[]
        for window in windows:
            spans=source_passages(window.text)
            if not 1<=len(spans)<=MAX_CANDIDATES:
                raise ValueError("categorical evidence requires 1..25 passages per window; adjust chunk settings explicitly")
            parts.append((window,{f"p{i+1:02d}":span for i,span in enumerate(spans)}))
        planned.append(parts)
    started=perf_counter()
    baseline=run_baseline(req,backend,baseline_only=True) if strategy=="two-stage" else None
    calls=[{**c,"stage":"baseline"} for c in baseline["call_metrics"]] if baseline else []
    results=[]
    selection_pairs=0
    candidate_pairs=0
    disagreement_windows=0
    for di,(doc,parts) in enumerate(zip(req.documents,planned)):
        candidates={k:{} for k in keys}
        observations={k:[] for k in keys}
        hits={k:[] for k in keys}
        for window,spans in parts:
            state={k:v.text for k,v in spans.items()}
            for i in range(0,len(keys),req.question_batch):
                batch={k:questions[k] for k in keys[i:i+req.question_batch]}
                reply,metrics=backend.select_passages(state,batch,joint=strategy=="joint")
                calls.append({**metrics,"stage":"joint" if strategy=="joint" else "evidence"})
                selection_pairs+=len(batch)
                if set(reply)!=set(batch):
                    raise ValueError("incomplete categorical evidence response")
                for k,value in reply.items():
                    if strategy=="joint":
                        match=value["match"]
                        ids=value["passages"]
                        if type(match) is not bool:
                            raise ValueError("invalid categorical match")
                    else:
                        match=baseline["results"][di]["decisions"][keys.index(k)]["window_decisions"][len(hits[k])]["match"]
                        ids=value
                    if (not isinstance(ids,list) or any(not isinstance(pid,str) or pid not in spans for pid in ids)
                            or len(ids)!=len(set(ids))):
                        raise ValueError("invalid categorical passage IDs")
                    hits[k].append(match)
                    disagreement_windows+=int(match!=bool(ids))
                    observations[k].append({"window_start":window.start,"window_end":window.end,
                                           "baseline_match":match,"passages_presented":len(spans),
                                           "selected_passage_ids":ids})
                    for pid in ids:
                        p=spans[pid]
                        lo,hi=window.start+p.start,window.start+p.end
                        candidates[k][lo,hi]={"passage_id":pid,"char_start":lo,"char_end":hi,
                                               "text":doc.text[lo:hi],"score":None,
                                               "score_semantics":"unavailable_categorical"}
        decisions=[]
        for k,r,a,_ in rows:
            relevant=any(hits[k])
            status="relevant" if relevant else "not_relevant" if len(parts)==1 else "uncertain"
            found=[v for _,v in sorted(candidates[k].items())]
            candidate_pairs+=int(bool(found))
            decisions.append({"requirement_id":r.id,"aspect_id":a.id,
                              "score":None,"score_semantics":"unavailable_categorical",
                              "status":status,"units":a.units if relevant else [],
                              "window_decisions":[{"char_start":w.start,"char_end":w.end,"match":v}
                                                  for (w,_),v in zip(parts,hits[k])],
                              "passage_evidence":{"status":"candidate_found" if found else "unresolved",
                                "coverage":"all_windows_presented_not_independent_passage_judgments",
                                "evidence_method":"categorical_passage_ids",
                                "window_results":observations[k],"evidence_candidates":found}})
        results.append({"document_id":doc.id,"window_count":len(parts),"decisions":decisions,
                        "matched_requirements":sorted({d["requirement_id"] for d in decisions if d["status"]=="relevant"})})
    observed=[c["usage"] for c in calls if c["usage"] is not None]
    return {"backend":backend.name,"requested_model":backend.model,
            "decision_protocol":"chat_json_boolean_and_passage_ids",
            "score_semantics":"unavailable_categorical","strategy":strategy,
            "question_batch":req.question_batch,"document_mode":req.document_mode,
            "question_language":req.question_language,"requested_evidence_mode":req.evidence_mode,
            "evidence_mode":"categorical_two_stage" if strategy=="two-stage" else "categorical_joint",
            "recovery_enabled":False,"threshold_applied":False,
            "pairs":len(rows)*len(req.documents),"evaluated_window_pairs":selection_pairs,
            "requests":len(calls),"baseline_requests":sum(c["stage"]=="baseline" for c in calls),
            "evidence_requests_attempted":sum(c["stage"]=="evidence" for c in calls),
            "joint_requests":sum(c["stage"]=="joint" for c in calls),
            "selection_window_pairs":selection_pairs,"candidate_pairs":candidate_pairs,
            "match_selection_disagreement_windows":disagreement_windows,
            "elapsed_seconds":perf_counter()-started,
            "model_usage":{"reported_calls":len(observed),"unknown_calls":len(calls)-len(observed),
                           **{k:sum(u[k] for u in observed) if observed else None
                              for k in ("prompt_tokens","completion_tokens","total_tokens")}},
            "call_metrics":calls,"results":results,
            "limitations":["categorical decisions, not native Noul probabilities",
                           "explicit benchmark presents all windows and all requirements, not native audit budget policy",
                           "no independent per-passage judgment; selected IDs are model candidates, not verified facts",
                           "no recovery, automatic promotion or silent retries",
                           "all-false multi-window remains uncertain"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--base-url",default="http://127.0.0.1:10100/inference/v1")
    p.add_argument("--model",required=True)
    p.add_argument("--strategy",required=True,choices=("two-stage","joint"))
    args=p.parse_args()
    raw=args.input.read_bytes()
    req=MatchRequest.model_validate(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique))
    backend=ChatDecisionBackend(args.base_url,args.model)
    try:
        report=run(req,backend,strategy=args.strategy)
    finally:
        backend.close()
    report["input_sha256"]=hashlib.sha256(raw).hexdigest()
    write_report(args.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("results","call_metrics")},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
