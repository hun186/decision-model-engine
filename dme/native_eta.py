"""Advisory wall-clock ETA for sequential model groups and bounded quality lanes."""
from __future__ import annotations
import json
import math
import statistics
from pathlib import Path
from . import native_resume


def positive_seconds(value):
    return type(value) in (int,float) and math.isfinite(value) and value>0


def lane_keys(plan):
    return [(m["provider"]+"-systemone",m["model"],d["dataset"],b)
            for m in plan["models"] for d in plan["datasets"] for b in plan["quality_batches"]]


_SINGLETON_FIELDS=("probe_question_count","probe_sha256","input_sha256","gold_sha256")
_COMPATIBLE_FIELDS=("case_workers","quality_repeat","quality_modes","quality_mode",
                    "quality_reference_scope","endpoint_transport","gpu_monitor")


def source_plan(report,current):
    """Recover exactly the signed plan, not the mutable result fields."""
    fields=set(current)-{"resume_signature",*_SINGLETON_FIELDS}
    if len(report["datasets"])==1:
        fields.update(_SINGLETON_FIELDS)
    return {key:report[key] for key in fields}


def load_history(sources,plan,endpoint,evaluator):
    """Read verified compatible lanes from explicitly selected terminal matrices.

    Different model lists, dataset lists and batch lists are allowed. Full
    resume remains exact-plan only. Never reuse another fixture by label alone.
    """
    samples={}
    identities={}
    seen=set()
    accepted=0
    targets={(m["provider"]+"-systemone",m["model"]):m for m in plan["models"]}
    datasets={d["dataset"]:d for d in plan["datasets"]}
    for source in sources:
        source=Path(source)
        raw=(source/"matrix.json").read_bytes()
        source_hash=native_resume.sha256(raw)
        if source_hash in seen:
            continue
        seen.add(source_hash)
        report=json.loads(raw)
        prior=source_plan(report,plan)
        if (prior["probe_batches"] or prior["case_workers"]!=2 or
                any(prior[k]!=plan[k] for k in _COMPATIBLE_FIELDS)):
            raise ValueError("historical execution policy differs")
        expected=native_resume.signature(prior,endpoint,evaluator)
        lanes,source_identities,verified_hash=native_resume.load_completed_lanes(source,prior,expected)
        if verified_hash!=source_hash:
            raise ValueError("history changed during read")
        prior_models={(m["provider"]+"-systemone",m["model"]):m for m in prior["models"]}
        prior_datasets={d["dataset"]:d for d in prior["datasets"]}
        observed=set()
        for entry in report.get("lane_timings",[]):
            key=tuple(entry["lane"])
            seconds=entry["wall_seconds"]
            if key in observed or key not in lanes or not positive_seconds(seconds):
                raise ValueError("invalid historical lane observation")
            observed.add(key)
            if any(row.get("resume_reused") for row in lanes[key]):
                raise ValueError("historical timing references reused work")
            model_key=key[:2]
            if (model_key not in targets or prior_models[model_key]!=targets[model_key]
                    or key[2] not in datasets or prior_datasets[key[2]]!=datasets[key[2]]):
                continue
            ident=source_identities[model_key]
            if model_key in identities and identities[model_key]!=ident:
                raise ValueError("conflicting historical model identities")
            identities[model_key]=ident
            samples.setdefault(key,[]).append(seconds)
            accepted+=1
    return samples,accepted,identities


def discard_model_history(samples,model_key):
    """Return removed observation count; no inference or scheduling change."""
    removed=0
    for key in list(samples):
        if key[:2]==model_key:
            removed+=len(samples.pop(key))
    return removed


def forecast(keys,workers,samples,finished,active,now):
    remaining=[k for k in keys if k not in finished]
    group_order=list(dict.fromkeys(k[:2] for k in remaining))
    predicted={}
    missing=[]
    overdue=[]
    exact=fallback=0
    for key in remaining:
        values=[v for v in samples.get(key,[]) if positive_seconds(v)]
        if values:
            exact+=1
        else:
            values=[v for k,vs in samples.items() if k[:3]==key[:3] for v in vs if positive_seconds(v)]
            if values:
                fallback+=1
        if not values:
            missing.append(key)
            continue
        elapsed=max(0,now-active[key]) if key in active else 0
        median=statistics.median(values)
        if elapsed>=median:
            overdue.append(key)
            continue
        predicted[key]=median-elapsed
    result={"status":"estimated","remaining_lanes":len(remaining),"finished_lanes":len(keys)-len(remaining),
            "active_lanes":len(active),"exact_history_lanes":exact,"same_model_dataset_fallback_lanes":fallback,
            "unknown_lanes":len(missing),"overdue_lanes":len(overdue),"estimated_remaining_seconds":None}
    if not remaining:
        result.update(status="finished",estimated_remaining_seconds=0.0)
        return result
    if missing or overdue:
        result["status"]="insufficient_or_overdue_history"
        return result
    total=0.0
    for group in group_order:
        group_keys=[k for k in remaining if k[:2]==group]
        running=[predicted[k] for k in group_keys if k in active]
        if len(running)>workers:
            raise ValueError("active lanes exceed configured worker count")
        slots=running+[0.0]*(workers-len(running))
        for key in group_keys:
            if key not in active:
                i=min(range(workers),key=slots.__getitem__)
                slots[i]+=predicted[key]
        total+=max(slots)
    result["estimated_remaining_seconds"]=total
    return result
