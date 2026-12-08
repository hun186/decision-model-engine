"""Offline experimental context planning; no network or tokenizer assumptions.

Serialized UTF-8 byte length is a load proxy, not a certified token bound.
Use only an explicitly accepted envelope budget for dispatch integration.
"""
from dataclasses import dataclass
import json
import re

MAX_CONTEXT = 2**24


def _positive(value):
    return type(value) is int and 0 < value <= MAX_CONTEXT


def observed_context(report):
    """Return a conservative point-in-time ceiling, or explicit unknown.

    Architecture/declared metadata can reduce but never replace the loaded
    runtime observation. All endpoint identities must agree.
    """
    unknown = {"status":"unknown","context_ceiling":None,
               "reason":"missing_or_inconsistent_runtime_metadata"}
    if not isinstance(report,dict) or report.get("status")!="observed" or report.get("same_reported_digest") is not True:
        return unknown
    endpoints=report.get("endpoints")
    if not isinstance(endpoints,list) or not 1<=len(endpoints)<=16:
        return unknown
    ceilings=[]
    identities=set()
    for row in endpoints:
        if not isinstance(row,dict) or row.get("status")!="observed" or row.get("loaded") is not True:
            return unknown
        digest=row.get("digest")
        if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",digest):
            return unknown
        identities.add(digest.lower())
        loaded=row.get("loaded_context_length")
        if not _positive(loaded):
            return unknown
        lengths=[loaded]
        for key in ("architecture_context_length","declared_num_ctx"):
            value=row.get(key)
            if value is not None:
                if not _positive(value):
                    return unknown
                lengths.append(value)
        ceilings.append(min(lengths))
    if len(identities)!=1:
        return unknown
    return {"status":"observed","context_ceiling":min(ceilings),
            "reason":"minimum_loaded_and_reported_limits"}


@dataclass(frozen=True)
class ContextBudget:
    context_ceiling: int
    reserve_tokens: int
    utilization_percent: int
    max_questions: int
    # A deliberately conservative proxy: one serialized byte per estimated unit.
    # The provider may tokenize/transform the state and questions differently.
    def __post_init__(self):
        if not _positive(self.context_ceiling):
            raise ValueError("invalid context ceiling")
        if type(self.reserve_tokens) is not int or not 0<=self.reserve_tokens<self.context_ceiling:
            raise ValueError("invalid reserve")
        if type(self.utilization_percent) is not int or not 1<=self.utilization_percent<=90:
            raise ValueError("invalid utilization")
        if type(self.max_questions) is not int or not 1<=self.max_questions<=100:
            raise ValueError("invalid question cap")
        if self.payload_budget<=0:
            raise ValueError("empty payload budget")

    @property
    def payload_budget(self):
        return self.context_ceiling*self.utilization_percent//100-self.reserve_tokens


def payload_size(model,state,questions):
    """Exact bytes for the planner's canonical serialization, not wire tokens."""
    return len(json.dumps({"model":model,"state":state,"questions":questions},
                          ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8"))


def plan_batches(model,state,questions,budget):
    """Greedy ordered packing, atomic planning, no silent drops or truncation.

    A singleton that exceeds the envelope blocks the entire plan. Callers must
    explicitly choose another strategy (such as smaller source windows).
    """
    if not isinstance(questions,dict) or not questions:
        raise ValueError("questions must be a nonempty mapping")
    if len(questions)>10000:
        raise ValueError("planner question count exceeded")
    batches=[]
    current={}
    for key,question in questions.items():
        if not isinstance(key,str) or not key:
            raise ValueError("invalid question ID")
        singleton={key:question}
        size=payload_size(model,state,singleton)
        if size>budget.payload_budget:
            return {"status":"blocked","reason":"singleton_exceeds_payload_budget",
                    "blocking_question_id":key,"blocking_payload_bytes":size,
                    "payload_budget":budget.payload_budget,"batches":[]}
        trial={**current,**singleton}
        if current and (len(trial)>budget.max_questions or
                        payload_size(model,state,trial)>budget.payload_budget):
            batches.append(current)
            current=singleton
        else:
            current=trial
    if current:
        batches.append(current)
    return {"status":"planned","payload_budget":budget.payload_budget,
            "batches":[{"question_ids":list(batch),"payload_bytes":payload_size(model,state,batch)}
                       for batch in batches],
            "estimated_units_are_tokens":False}
