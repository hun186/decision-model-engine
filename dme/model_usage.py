"""Optional request-local, aggregate System One usage observations.

Only validated decisions contribute reported token totals. Missing usage is
unknown, not zero. No payload bodies, IDs, credentials or endpoint URLs are
retained. Context variables are explicitly installed in document workers.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock
from time import perf_counter
from .context_budget import payload_size

_current = ContextVar("model_usage", default=None)
SUM_FIELDS = ("attempted_calls","validated_calls","failed_calls","usage_reported_calls",
              "usage_unknown_calls","input_tokens_reported","output_tokens_reported",
              "reported_payload_bytes","attempted_questions","call_seconds")
MAX_FIELDS = ("max_reported_input_tokens","max_reported_payload_bytes",
              "max_observed_input_tokens_per_payload_byte")
KINDS = ("baseline","typed")


def _empty():
    return {**dict.fromkeys(SUM_FIELDS,0),**dict.fromkeys(MAX_FIELDS,0)}


def _usage(payload):
    value=payload.get("usage") if isinstance(payload,dict) else None
    if not isinstance(value,dict):
        return None
    counts=(value.get("input_tokens"),value.get("output_tokens"))
    if any(type(n) is not int or not 0<=n<=2**63-1 for n in counts):
        return None
    return counts


class UsageCollector:
    def __init__(self):
        self._lock=Lock()
        self._rows={kind:_empty() for kind in KINDS}

    def record(self,kind,*,size,questions,seconds,valid,payload):
        usage=_usage(payload) if valid else None
        with self._lock:
            row=self._rows[kind]
            row["attempted_calls"]+=1
            row["attempted_questions"]+=questions
            row["call_seconds"]+=seconds
            row["validated_calls"]+=int(valid)
            row["failed_calls"]+=int(not valid)
            row["usage_reported_calls"]+=int(usage is not None)
            row["usage_unknown_calls"]+=int(usage is None)
            if usage is not None:
                n,m=usage
                row["input_tokens_reported"]+=n
                row["output_tokens_reported"]+=m
                row["reported_payload_bytes"]+=size
                row["max_reported_input_tokens"]=max(row["max_reported_input_tokens"],n)
                row["max_reported_payload_bytes"]=max(row["max_reported_payload_bytes"],size)
                row["max_observed_input_tokens_per_payload_byte"]=max(
                    row["max_observed_input_tokens_per_payload_byte"],n/size if size else 0)

    @contextmanager
    def activate(self):
        token=_current.set(self)
        try:
            yield
        finally:
            _current.reset(token)

    def snapshot(self):
        with self._lock:
            return {"scope":"request_local_systemone_http_attempts",
                    "source":"provider_reported_usage_on_validated_responses",
                    "by_kind":{k:dict(v) for k,v in self._rows.items()}}


def merge_usage(left,right):
    """Combine completed document groups without double-counting maxima."""
    for kind in KINDS:
        a,b=left["by_kind"][kind],right["by_kind"][kind]
        for key in SUM_FIELDS:
            a[key]+=b[key]
        for key in MAX_FIELDS:
            a[key]=max(a[key],b[key])


def observe_call(model,state,questions,kind,send,validate):
    collector=_current.get()
    if collector is None:
        return validate(send())
    size=payload_size(model,state,questions)
    started=perf_counter()
    payload=None
    valid=False
    try:
        payload=send()
        result=validate(payload)
        valid=True
        return result
    finally:
        collector.record(kind,size=size,questions=len(questions),
                         seconds=perf_counter()-started,valid=valid,payload=payload)
