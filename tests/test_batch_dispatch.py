import time
from threading import Lock

import pytest
from dme.core import MatchRequest, match, compile_questions
from dme.batch_dispatch import EnvelopeBackend, PayloadLimitError, dispatch_batches
from dme.context_budget import payload_size
from dme.evidence_probe import build_probe
from dme.jobs import Jobs

TEXT = "🚀甲。乙。丙。"

class Fake:
    name="synthetic"
    model="test-model"
    max_questions=100
    supports_parallel_documents=True
    def __init__(self, suppress=False):
        self.calls=[]
        self.suppress=suppress
    def predict(self,state,questions):
        self.calls.append((state,questions))
        return dict.fromkeys(questions,.95)
    def predict_typed(self,state,questions):
        self.calls.append((state,questions))
        result={}
        for k,q in questions.items():
            if q["type"]=="choice":
                winner=next(iter(q["criteria"]))
                result[k]={"type":"choice","choice":winner,"confidence":1.,
                           "probabilities":{x:float(x==winner) for x in q["criteria"]}}
            else:
                local=k.split("_",1)[-1]
                result[k]={"type":"noul","noul":.7 if self.suppress and local=="overall" else .95}
        return result

def request(mode="shadow_shared", **kwargs):
    return MatchRequest.model_validate({
        "documents":[{"id":"d","text":TEXT}],
        "requirements":[{"id":"r","title":"test","aspects":[
            {"id":str(i),"focus":"能源建設"} for i in range(4)]}],
        "evidence_mode":mode,"question_batch":20,**kwargs})

def envelope(req):
    # Fit every singleton in all original and shared probes, but not
    # the combined question set. No provider tokenizer claim.
    values=[]
    for key,_,_,q in compile_questions(req.requirements):
        values.append(payload_size("test-model",TEXT,{key:q}))
        probe=build_probe(TEXT,q["instructions"],mode="mixed",state_format="object")
        for k,v in probe.questions.items():
            values.append(payload_size("test-model",probe.state,{"r000_"+k:v}))
    return max(values)+100

@pytest.mark.parametrize("mode",["off","shadow","shadow_audit","shadow_grouped","shadow_shared","shadow_shared_grouped"])
def test_envelope_keeps_actual_dispatch_counts_and_verdicts(mode):
    req=request(mode)
    baseline=match(req,Fake())
    limit=envelope(req)
    fake=Fake()
    result=match(req.model_copy(update={"batch_payload_budget_bytes":limit}),fake)
    assert result["requests"]==len(fake.calls)>baseline["requests"]
    assert all(payload_size(fake.model,state,qs)<=limit for state,qs in fake.calls)
    assert result["batch_capacity_basis"]=="canonical_utf8_bytes_not_tokens"
    assert result["evaluated_window_pairs"]==baseline["evaluated_window_pairs"]
    if mode!="off":
        assert result["evidence_questions_attempted"]==baseline["evidence_questions_attempted"]
        assert result["evidence_failed_pairs"]==0
    for a,b in zip(result["results"][0]["decisions"],baseline["results"][0]["decisions"]):
        assert a["status"]==b["status"] and a["score"]==b["score"]
        if mode!="off":
            assert a["passage_evidence"]["evidence_candidates"]==b["passage_evidence"]["evidence_candidates"]

def test_atomic_block_no_backend_calls():
    fake=Fake()
    with pytest.raises(PayloadLimitError):
        match(request("off",batch_payload_budget_bytes=256),fake)
    assert fake.calls==[]

def test_evidence_block_is_explicit_without_inventing_failed_calls():
    req=request()
    limit=max(payload_size("test-model",TEXT,{key:q}) for key,_,_,q in compile_questions(req.requirements))
    fake=Fake()
    result=match(req.model_copy(update={"batch_payload_budget_bytes":limit}),fake)
    assert result["evidence_requests_attempted"]==0
    assert result["evidence_incomplete_pairs"]==4
    assert result["evidence_failed_pairs"]==0
    assert all(d["passage_evidence"]["window_results"][0]["status"]=="skipped_payload_budget"
               for d in result["results"][0]["decisions"])

def test_recovery_and_async_physical_accounting():
    req=request(recovery_question_budget=2,documents=[{"id":"a","text":TEXT},{"id":"b","text":TEXT}])
    limit=envelope(req)+400
    req=req.model_copy(update={"batch_payload_budget_bytes":limit})
    fake=Fake(suppress=True)
    jobs=Jobs(fake,Lock())
    try:
        key=jobs.submit(req)["job_id"]
        deadline=time.monotonic()+3
        while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert jobs.status(key)["status"]=="completed"
        result=jobs.result(key)
        assert result["requests"]==len(fake.calls)
        assert result["recovery_candidate_pairs"]==8
        assert result["recovery_questions_attempted"]==16
        assert all(payload_size(fake.model,state,qs)<=limit for state,qs in fake.calls)
    finally:
        jobs.close()

def test_envelope_wrapper_only_plans_and_does_not_mutate_backend():
    fake=Fake()
    wrapped=EnvelopeBackend(fake,500)
    q={"a":{"type":"noul","instructions":"短"},"b":{"type":"noul","instructions":"長"*300}}
    with pytest.raises(PayloadLimitError):
        dispatch_batches(wrapped,TEXT,q,20)
    assert not hasattr(fake,"payload_budget_bytes")
    assert fake.calls==[]
