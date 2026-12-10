"""Read-only, terminal-output continuation for the local D3 benchmark."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from .native_output_lock import output_lease

MAX_JSON=16*1024*1024
MAX_LOG=128*1024*1024
MAX_TOTAL_LOG=256*1024*1024


def file_digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def read_limited(path,limit):
    with path.open("rb") as f:
        raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError("resume source exceeds size limit")
    return raw


def _finite(value):
    n=float(value)
    if not math.isfinite(n):raise ValueError("nonfinite resume number")
    return n


def _bad_constant(value):
    raise ValueError("nonfinite resume constant")


def decode(raw):
    return json.loads(raw,parse_float=_finite,parse_constant=_bad_constant)


def load(source,signature,models,records,repeat,questions,parse_answers):
    """Reuse complete request observations only; never trust a score without its response."""
    source=Path(source)
    required={(r["image_id"],rep) for r in records for rep in range(1,repeat+1)}
    reused={};identities={};total=0
    with output_lease(source):
        summary_path=source/"summary.json"
        raw=read_limited(summary_path,MAX_JSON)
        report=decode(raw)
        source_hash=hashlib.sha256(raw).hexdigest()
        if (report.get("run_status") not in ("interrupted","completed_with_errors","completed","failed")
                or report.get("resume_protocol")!="d3-terminal-v1"
                or report.get("resume_signature")!=signature or report.get("models")!=models):
            raise ValueError("resume source not terminal or incompatible")
        configs=report["configs"]
        if not isinstance(configs,list) or len(configs)>len(models):
            raise ValueError("invalid source model results")
        seen=set()
        for config in configs:
            model=config["model"]
            if model not in models or model in seen:
                raise ValueError("unknown or duplicate source model")
            seen.add(model)
            if config.get("status") not in ("interrupted","completed_with_errors","completed"):
                continue
            folder=source/model.replace(":","_")
            if decode(read_limited(folder/"result.json",MAX_JSON))!=config:
                raise ValueError("source result differs from summary")
            if not config.get("identity_verified"):
                continue
            initial=config["initial_model_metadata"]["digest"]
            if initial!=config.get("final_digest"):
                raise ValueError("source model digest mismatch")
            logs=read_limited(folder/"requests.jsonl",MAX_LOG)
            total+=len(logs)
            if total>MAX_TOTAL_LOG:
                raise ValueError("resume aggregate log exceeds limit")
            if hashlib.sha256(logs).hexdigest()!=config.get("requests_sha256"):
                raise ValueError("source request log checksum mismatch")
            if logs and not logs.endswith(b"\n"):
                raise ValueError("source request log incomplete")
            rows=logs.splitlines()
            if len(rows)!=config.get("represented_image_requests") or len(rows)>len(required):
                raise ValueError("source request count mismatch")
            complete={};observed=set()
            for line in rows:
                obs=decode(line)
                key=(obs["image_id"],obs["repeat"])
                if type(obs["repeat"]) is not int or key not in required or key in observed:
                    raise ValueError("duplicate or unknown source image request")
                observed.add(key)
                scores=obs["scores"]
                if not isinstance(scores,dict) or set(scores)!=set(questions):
                    raise ValueError("source score IDs mismatch")
                if obs.get("error") is not None or any(v is None for v in scores.values()):
                    continue
                actual=parse_answers(obs["response"],questions)
                if (any(v is None for v in actual.values()) or actual!=scores
                        or any(type(v) not in (int,float) or not 0<=v<=1 for v in scores.values())):
                    raise ValueError("source response and saved scores mismatch")
                seconds=obs["elapsed_seconds"]
                if type(seconds) not in (int,float) or not 0<seconds<1e9:
                    raise ValueError("invalid source duration")
                complete[key]=obs
            if len(complete)!=config.get("complete_image_responses"):
                raise ValueError("source complete request count mismatch")
            if complete:
                reused[model]=complete
                identities[model]=initial
        if read_limited(summary_path,MAX_JSON)!=raw:
            raise ValueError("source summary changed during read")
    return reused,identities,source_hash
