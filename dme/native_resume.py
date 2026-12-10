"""Read-only continuation of fully completed, paired native quality lanes."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from .ollama_capabilities import digest
from .native_output_lock import output_lease


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def signature(plan, endpoint, evaluator):
    root=Path(__file__).resolve().parent
    code={p.relative_to(root).as_posix():sha256(p.read_bytes())
          for p in sorted(root.rglob("*.py"))}
    code["fixture_evaluator"]=sha256(evaluator.read_bytes())
    # Local output only. Never store the literal private endpoint in reports.
    payload={"schema":1,"plan":plan,"endpoint_sha256":sha256(endpoint.encode()),
             "python":list(sys.version_info[:3]),"code":code}
    return sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode())


def lane_key(row):
    return tuple(row[k] for k in ("backend","requested_model","dataset","batch"))


def case_key(row):
    return row["quality_mode"],row["repeat"]


def identity(meta, model):
    if meta["model"]!=model:
        raise ValueError("model identity mismatch")
    return (digest(meta["digest"]),meta.get("quantization"),meta.get("architecture"),
            meta.get("architecture_context_length"),meta.get("declared_num_ctx"),
            meta.get("configured_question_limit"))


def summary_fields(row):
    detail={k:v for k,v in row.items() if k not in ("result","answers","call_metrics","metrics")}
    detail["metrics"]={k:v for k,v in row.get("metrics",{}).items() if k!="decisions"}
    return detail


def load_completed_lanes(source, plan, expected_signature):
    """Normal continuation; only terminal source runs are eligible."""
    return _load_completed_lanes(source,plan,expected_signature,
                                 ("interrupted","completed","failed"))


def recover_completed_lanes(source,plan,expected_signature):
    """Read only indexed complete lanes while holding the abandoned writer lease."""
    with output_lease(source):
        return _load_completed_lanes(source,plan,expected_signature,
                                     ("running","persistence_failed"),recover=True)


def _load_completed_lanes(source,plan,expected_signature,allowed_statuses,*,recover=False):
    source=Path(source)
    matrix=source/"matrix.json"
    raw=matrix.read_bytes()
    report=json.loads(raw)
    if report.get("run_status") not in allowed_statuses:
        raise ValueError("source run status is incompatible with continuation mode")
    if recover and report.get("checkpoint_protocol")!="local_writer_lease_v1":
        raise ValueError("source has no supported recovery protocol")
    if report.get("resume_signature")!=expected_signature:
        raise ValueError("source plan, endpoint or code mismatch")
    for dataset in plan["datasets"]:
        for kind in ("input","gold"):
            if sha256((source/f"{dataset['dataset']}-{kind}.json").read_bytes())!=dataset[f"{kind}_sha256"]:
                raise ValueError("source fixture checksum mismatch")
    expected={(m["provider"]+"-systemone",m["model"],d["dataset"],b)
              for m in plan["models"] for d in plan["datasets"] for b in plan["quality_batches"]}
    required={(mode,rep) for mode in plan["quality_modes"] for rep in range(1,plan["quality_repeat"]+1)}
    groups={}
    seen_files=set()
    for summary in report["cases"]:
        name=summary["detail_file"]
        if not isinstance(name,str) or not re.fullmatch(r"case-[0-9]{4,}\.json",name) or name in seen_files:
            raise ValueError("invalid or duplicate case file reference")
        seen_files.add(name)
        detail=(source/name).read_bytes()
        if sha256(detail)!=summary.get("detail_sha256"):
            raise ValueError("source case checksum mismatch")
        row=json.loads(detail)
        if summary_fields(row)!={k:v for k,v in summary.items() if k not in ("detail_file","detail_sha256")}:
            raise ValueError("source detail and summary mismatch")
        if row.get("suite")=="model_preflight":
            continue
        key=lane_key(row)
        case=case_key(row)
        if row.get("suite")!="stress" or key not in expected or case not in required:
            raise ValueError("source case outside plan")
        lane=groups.setdefault(key,{})
        if case in lane:
            raise ValueError("duplicate source case")
        lane[case]=row
    complete={}
    identities={}
    for key,lane in groups.items():
        if set(lane)!=required or any(r["status"]!="completed" for r in lane.values()):
            continue
        model=key[1]
        values={identity(row[boundary],model) for row in lane.values()
                for boundary in ("model_metadata","metadata_before","metadata_after")}
        if len(values)!=1:
            raise ValueError("source lane model metadata mismatch")
        observed=values.pop()
        model_key=key[:2]
        if model_key in identities and identities[model_key]!=observed:
            raise ValueError("source model identity changed across lanes")
        identities[model_key]=observed
        complete[key]=list(lane.values())
    if matrix.read_bytes()!=raw:
        raise ValueError("source matrix changed during read")
    return complete,identities,sha256(raw)
