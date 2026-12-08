"""Operator-run categorical comparison with the original DME input format."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from .benchmark import write_report
from .chunks import Chunk, split_text
from .core import MatchRequest, compile_questions
from .generative import ChatDecisionBackend, MAX_BATCH, unique


def run(req,backend,*,baseline_only=False):
    if req.evidence_mode!="off" and not baseline_only:
        raise ValueError("explicit baseline_only required: categorical evidence not implemented")
    if req.question_batch>MAX_BATCH:
        raise ValueError("categorical question cap exceeded")
    if req.batch_payload_budget_bytes is not None:
        raise ValueError("native payload budget not supported by categorical backend")
    rows=compile_questions(req.requirements,req.question_language)
    questions={qid:q for qid,_,_,q in rows}
    keys=list(questions)
    results=[]
    calls=[]
    started=perf_counter()
    evaluated=0
    for doc in req.documents:
        windows=(split_text(doc.text,req.chunk_chars,req.chunk_overlap)
                 if req.document_mode=="chunked" else [Chunk(0,len(doc.text),doc.text)])
        hits={qid:[] for qid in keys}
        for window in windows:
            for i in range(0,len(keys),req.question_batch):
                batch={k:questions[k] for k in keys[i:i+req.question_batch]}
                reply,metrics=backend.decide(window.text,batch)
                if set(reply)!=set(batch) or any(type(v) is not bool for v in reply.values()):
                    raise ValueError("categorical backend contract violation")
                calls.append(metrics)
                evaluated+=len(batch)
                for k,v in reply.items():
                    hits[k].append(v)
        decisions=[]
        for qid,r,a,_ in rows:
            relevant=any(hits[qid])
            status="relevant" if relevant else "not_relevant" if len(windows)==1 else "uncertain"
            decisions.append({"requirement_id":r.id,"aspect_id":a.id,
                              "score":None,"score_semantics":"unavailable_categorical",
                              "status":status,"units":a.units if relevant else [],
                              "window_decisions":[{"char_start":w.start,"char_end":w.end,"match":v}
                                                  for w,v in zip(windows,hits[qid])]})
        results.append({"document_id":doc.id,"window_count":len(windows),"decisions":decisions,
                        "matched_requirements":sorted({d["requirement_id"] for d in decisions if d["status"]=="relevant"})})
    observed=[c["usage"] for c in calls if c["usage"] is not None]
    return {"backend":backend.name,"requested_model":backend.model,
            "decision_protocol":"chat_json_boolean","score_semantics":"unavailable_categorical",
            "question_batch":req.question_batch,"document_mode":req.document_mode,
            "question_language":req.question_language,
            "requested_evidence_mode":req.evidence_mode,"evidence_mode":"off",
            "recovery_enabled":False,"threshold_applied":False,
            "pairs":len(rows)*len(req.documents),"evaluated_window_pairs":evaluated,
            "requests":len(calls),"elapsed_seconds":perf_counter()-started,
            "model_usage":{"reported_calls":len(observed),"unknown_calls":len(calls)-len(observed),
                           **{k:sum(u[k] for u in observed) if observed else None
                              for k in ("prompt_tokens","completion_tokens","total_tokens")}},
            "call_metrics":calls,"results":results,
            "limitations":["categorical decisions, not native Noul probabilities",
                           "classification only; no passage evidence or recovery",
                           "multi-window all-false is uncertain, matching native negative coverage convention",
                           "usage totals cover reported calls only"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--base-url",default="http://127.0.0.1:10100/inference/v1")
    p.add_argument("--model",required=True)
    p.add_argument("--baseline-only",action="store_true",
                   help="Explicitly skip requested evidence/recovery stages")
    args=p.parse_args()
    raw=args.input.read_bytes()
    req=MatchRequest.model_validate(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique))
    b=ChatDecisionBackend(args.base_url,args.model)
    try:
        report=run(req,b,baseline_only=args.baseline_only)
    finally:
        b.close()
    report["input_sha256"]=hashlib.sha256(raw).hexdigest()
    write_report(args.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("results","call_metrics")},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
