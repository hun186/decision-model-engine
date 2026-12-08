import time
from threading import Lock
from dme.core import MatchRequest, match
from dme.jobs import Jobs

TEXT = "🚀甲。" + "乙。" * 25 + "丙。"

class Fake:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True
    def __init__(self, fail_at=None):
        self.calls = 0
        self.fail_at = fail_at
    def predict(self, state, questions):
        return dict.fromkeys(questions,.95)
    def predict_typed(self, state, questions):
        self.calls += 1
        if self.calls == self.fail_at:
            raise RuntimeError("private")
        out={}
        for k,q in questions.items():
            if q["type"]=="choice":
                winner=next(iter(q["criteria"]))
                out[k]={"type":"choice","choice":winner,"confidence":1.,
                        "probabilities":{x:float(x==winner) for x in q["criteria"]}}
            else:
                out[k]={"type":"noul","noul":.95}
        return out

def request(mode="shadow_shared_grouped", **kwargs):
    return MatchRequest.model_validate({
        "documents":[{"id":"d","text":TEXT}],
        "requirements":[{"id":"r","title":"test","aspects":[
            {"id":str(i),"focus":"f"} for i in range(4)]}],
        "evidence_mode":mode,"question_batch":20,"audit_question_budget":31,**kwargs})

def test_shared_grouped_equal_work_and_source_offsets():
    independent=match(request("shadow_grouped"),Fake())
    shared=match(request(),Fake())
    assert shared["evidence_questions_attempted"]==independent["evidence_questions_attempted"]==124
    assert shared["evidence_requests_attempted"]==7
    assert independent["evidence_requests_attempted"]==12
    assert shared["evidence_request_accounting"]=="physical_shared_batches"
    for a,b in zip(independent["results"][0]["decisions"],shared["results"][0]["decisions"]):
        assert a["score"]==b["score"] and a["status"]==b["status"]
        x,y=a["passage_evidence"],b["passage_evidence"]
        assert x["evidence_candidates"]==y["evidence_candidates"]
        assert y["windows_completed"]==1
        assert y["window_results"][0]["passages_checked"]==27
        for c in y["evidence_candidates"]:
            assert c["text"]==TEXT[c["char_start"]:c["char_end"]]

def test_partial_group_budget_is_explicit():
    req=request().model_copy(update={"audit_question_budget":27})
    r=match(req,Fake())
    assert r["evidence_questions_attempted"]==108
    assert r["evidence_incomplete_pairs"]==4
    for d in r["results"][0]["decisions"]:
        e=d["passage_evidence"]
        assert e["windows_completed"]==0
        assert e["window_results"][0]["passages_checked"]==25
        assert e["window_results"][0]["passages_not_checked"]==2

def test_shared_failure_never_claims_complete_coverage():
    r=match(request(),Fake(fail_at=1))
    assert r["evidence_failed_pairs"]>0
    assert r["evidence_incomplete_pairs"]>0
    assert "private" not in str(r)
    for d in r["results"][0]["decisions"]:
        e=d["passage_evidence"]
        if e["windows_failed"]:
            assert e["windows_completed"]==0
            assert e["window_results"][0]["passages_not_checked"]>0

def test_jobs_use_physical_counts():
    req=request(documents=[{"id":"a","text":TEXT},{"id":"b","text":TEXT}])
    jobs=Jobs(Fake(),Lock())
    try:
        key=jobs.submit(req)["job_id"]
        deadline=time.monotonic()+3
        while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert jobs.status(key)["status"]=="completed"
        r=jobs.result(key)
        assert r["evidence_requests_attempted"]==14
        assert r["evidence_questions_attempted"]==248
        assert r["requests"]==16
    finally:
        jobs.close()
