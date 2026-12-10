"""Offline aggregation of #57+ native matrix results. No model or GPU access."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from .benchmark import write_report
from .ollama_capabilities import digest


def numeric(value):
    return value if type(value) in (int,float) and math.isfinite(value) and value>=0 else None


def stats(values,expected):
    values=[v for v in values if v is not None]
    return {"observations":len(values),"expected":expected,
            "median":statistics.median(values) if values else None,
            "min":min(values,default=None),"max":max(values,default=None)}


def get(row,*keys):
    for key in keys:
        if not isinstance(row,dict):
            return None
        row=row.get(key)
    return row


def gpu_headroom(row):
    gpu=row.get("gpu",{})
    devices=gpu.get("gpus",{})
    if (gpu.get("scope")!="inference_host_operator_asserted_all_visible_gpus_not_process_specific"
            or gpu.get("monitor_mode") not in ("local","ssh")
            or gpu.get("host_association")!="operator_asserted_not_verified"
            or gpu.get("status")!="observed" or not devices or gpu.get("sample_errors")!=0):
        return None
    values=[numeric(v.get("min_sampled_free_mib")) for v in devices.values()]
    return min(values) if all(v is not None for v in values) else None


METRICS={
    "elapsed_seconds":("elapsed_seconds",),
    "ollama_loaded_vram_bytes":("metadata_after","loaded_vram_bytes"),
    "questions_per_second":("cost","validated_questions_per_second"),
    "actual_max_batch":("cost","max_actual_batch"),
    "physical_calls":("cost","attempted_calls"),
    "call_p95_seconds":("cost","call_p95_seconds"),
    "classification_f1":("metrics","classification","f1"),
    "evidence_f1":("metrics","evidence","character_f1"),
    "evidence_precision":("metrics","evidence","character_precision"),
    "evidence_recall":("metrics","evidence","character_recall"),
    "full_span_recall":("metrics","evidence","span_recall_full"),
    "probe_decision_agreement":("quality_parity","decision_agreement"),
    "probe_max_score_delta":("quality_parity","max_abs_score_delta"),
    "original_evidence_set_agreement":("original_audit_comparison","exact_evidence_set_agreement"),
}


def planned_groups(report):
    plan={}
    for model in report["models"]:
        for dataset in report["datasets"]:
            for suite,batches,reps,modes in (
                ("probe",report["probe_batches"],report["probe_repeat"],[None]),
                ("stress",report["quality_batches"],report["quality_repeat"],report["quality_modes"])):
                if type(reps) is not int or not 1<=reps<=5:
                    raise ValueError("invalid repeat count")
                for batch in batches:
                    if type(batch) is not int or not 1<=batch<=100:
                        raise ValueError("invalid batch")
                    for mode in modes:
                        key=(model["provider"]+"-systemone",model["model"],dataset["dataset"],suite,mode,batch)
                        if key in plan:
                            raise ValueError("duplicate plan group")
                        plan[key]=(reps,model["configured_batch_cap"],dataset)
    return plan


def summarize(report):
    plan=planned_groups(report)
    rows={k:{} for k in plan}
    blocked=[]
    for row in report["cases"]:
        if row.get("suite")=="model_preflight":
            blocked.append({k:row.get(k) for k in ("backend","requested_model","dataset","status","error_type","http_status")})
            continue
        key=tuple(row.get(k) for k in ("backend","requested_model","dataset","suite","quality_mode","batch"))
        if key not in plan:
            raise ValueError("case outside declared plan")
        rep=row.get("repeat")
        if type(rep) is not int or not 1<=rep<=plan[key][0] or rep in rows[key]:
            raise ValueError("unexpected or duplicate repeat")
        rows[key][rep]=row
    groups=[]
    for key,(expected,cap,dataset) in plan.items():
        backend,model,label,suite,mode,batch=key
        recorded=list(rows[key].values())
        complete=[r for r in recorded if r.get("status")=="completed"]
        identities=set()
        identity_invalid=False
        for row in complete:
            try:
                meta=row["model_metadata"]
                if meta["model"]!=model:
                    raise ValueError("model mismatch")
                ident=(digest(meta["digest"]),meta.get("quantization"),meta.get("architecture"))
                for boundary in ("metadata_before","metadata_after"):
                    other=row[boundary]
                    if (other["model"]!=model or (digest(other["digest"]),other.get("quantization"),other.get("architecture"))!=ident):
                        raise ValueError("case identity mismatch")
                identities.add(ident)
            except (KeyError,TypeError,ValueError):
                identity_invalid=True
        counts=dict(Counter(r.get("status","unknown") for r in recorded))
        if batch>cap:
            status="unsupported_batch" if all(r.get("status")=="unsupported_batch" for r in recorded) else "inconsistent_cap"
        elif len(complete)!=expected:
            status="incomplete"
        elif identity_invalid or len(identities)!=1:
            status="identity_unverified"
        else:
            status="completed"
        metrics={name:stats([numeric(get(r,*path)) for r in complete],expected) for name,path in METRICS.items()}
        metrics["sampled_min_free_mib"]=stats([gpu_headroom(r) for r in complete],expected)
        ident=next(iter(identities)) if len(identities)==1 and not identity_invalid else (None,None,None)
        groups.append({"backend":backend,"model":model,"dataset":label,"requirement_count":dataset["requirement_count"],
            "input_sha256":dataset["input_sha256"],"gold_sha256":dataset["gold_sha256"],
            "suite":suite,"quality_mode":mode,"batch":batch,"configured_batch_cap":cap,
            "expected_repeats":expected,"recorded_repeats":len(recorded),"completed_repeats":len(complete),
            "status":status,"case_status_counts":counts,"digest":ident[0],"quantization":ident[1],
            "architecture":ident[2],"metrics":metrics})
    return {"groups":groups,"preflight_blockers":blocked,
            "planned_cases":sum(g["expected_repeats"] for g in groups),
            "recorded_cases":sum(g["recorded_repeats"] for g in groups),
            "completed_cases":sum(g["completed_repeats"] for g in groups),
            "group_status_counts":dict(Counter(g["status"] for g in groups)),
            "limitations":["descriptive statistics of one operator matrix only; no cross-run pooling",
                           "incomplete groups and unverified identities are not validated configurations",
                           "GPU headroom is the lowest sampled free memory across operator-associated inference-host devices, not an allocation guarantee",
                           "legacy GPU rows without explicit host association and disabled/failed monitoring have unknown headroom; Ollama model VRAM is not free device memory",
                           "probe parity uses batch 1, not gold; stress metrics use synthetic gold",
                           "no automatic model or batch selection; no production policy change"]}


def write_csv(path,groups):
    fields=["backend","model","digest","quantization","dataset","requirement_count","suite","quality_mode",
            "batch","status","expected_repeats","recorded_repeats","completed_repeats"]
    keys=[*METRICS,"sampled_min_free_mib"]
    columns=fields+[f"{k}_{suffix}" for k in keys for suffix in ("observations","median","min","max")]
    with path.open("w",encoding="utf-8-sig",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=columns)
        w.writeheader()
        for g in groups:
            row={k:g[k] for k in fields}
            # Spreadsheet-safe literal model identifiers.
            for k,v in row.items():
                if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r","\n")):
                    row[k]="'"+v
            for key in keys:
                row.update({f"{key}_{suffix}":g["metrics"][key][suffix] for suffix in ("observations","median","min","max")})
            w.writerow(row)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--matrix",type=Path,required=True,help="matrix.json from #57 or later")
    p.add_argument("--out",type=Path,required=True,help="new summary directory")
    a=p.parse_args()
    raw=a.matrix.read_bytes()
    summary=summarize(json.loads(raw.decode("utf-8-sig")))
    import hashlib
    summary["source_matrix_sha256"]=hashlib.sha256(raw).hexdigest()
    a.out.mkdir(parents=True,exist_ok=False)
    write_report(a.out/"aggregate.json",summary)
    write_csv(a.out/"aggregate.csv",summary["groups"])
    print(json.dumps({k:v for k,v in summary.items() if k not in ("groups","preflight_blockers")},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
