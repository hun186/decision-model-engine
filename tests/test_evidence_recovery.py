import time
from threading import Lock

import pytest
from pydantic import ValidationError
from dme.core import MatchRequest, match
from dme.jobs import Jobs


TEXT = "🚀甲。乙。丙。"


class Fake:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, baseline=.95, overall=.7, passage=.95, recover=.95, fail=False):
        self.baseline, self.overall, self.passage = baseline, overall, passage
        self.recover, self.fail = recover, fail
        self.rechecks = []

    def predict(self, state, questions):
        return dict.fromkeys(questions, self.baseline)

    def predict_typed(self, state, questions):
        if "target" in state:
            self.rechecks.append(state)
            if self.fail:
                raise RuntimeError("private error")
            return {k: {"type":"noul", "noul":self.recover} for k in questions}
        out = {}
        for k,q in questions.items():
            local = k.split("_",1)[-1]
            if q["type"] == "choice":
                out[k] = {"type":"choice","choice":"p01","confidence":1.,
                          "probabilities":{x:float(x=="p01") for x in q["criteria"]}}
            else:
                out[k] = {"type":"noul","noul":self.overall if local=="overall"
                          else self.passage if local=="p01" else .1}
        return out


def request(**kwargs):
    return MatchRequest.model_validate({
        "documents":[{"id":"d","text":TEXT}],
        "requirements":[{"id":"r","title":"t","aspects":[{"id":"a","focus":"f","units":["u"]}]}],
        "evidence_mode":"shadow_shared","question_batch":20, **kwargs})


def test_recovery_preserves_baseline_and_original_candidates():
    old = match(request(), Fake())
    fake = Fake()
    new = match(request(recovery_question_budget=6), fake)
    a,b = old["results"][0]["decisions"][0],new["results"][0]["decisions"][0]
    assert {k:v for k,v in b.items() if k!="evidence_recovery"}==a
    assert "evidence_recovery" not in a
    recovery=b["evidence_recovery"]
    assert recovery["strategy"]=="suppressed_passage_first"
    assert recovery["status"]=="candidate_found"
    assert len(fake.rechecks)==1
    assert fake.rechecks[0]=={"target":"🚀甲。","before":"","after":"乙。丙。"}
    c=recovery["evidence_candidates"][0]
    assert c["text"]==TEXT[c["char_start"]:c["char_end"]]
    assert new["requests"]==old["requests"]+1
    assert new["evidence_questions_attempted"]==old["evidence_questions_attempted"]+2
    assert new["recovery_candidate_pairs"]==1


def test_budget_and_failure_are_explicit():
    fake=Fake(recover=.4)
    r=match(request(recovery_question_budget=5),fake)
    assert r["recovery_requests_attempted"]==2
    assert r["recovery_questions_attempted"]==4
    assert r["recovery_candidate_pairs"]==0
    assert r["results"][0]["decisions"][0]["evidence_recovery"]["status"]=="unresolved"
    failed=match(request(recovery_question_budget=6),Fake(fail=True))
    assert failed["recovery_failed_pairs"]==1
    assert failed["recovery_requests_attempted"]==1
    assert failed["recovery_questions_attempted"]==2
    assert not failed["results"][0]["decisions"][0]["evidence_recovery"]["evidence_candidates"]
    assert "private error" not in str(failed)


@pytest.mark.parametrize("fake,options,reason",[
    (Fake(baseline=.05),{"audit_negative_percent":100},"baseline_negative"),
    (Fake(overall=.95),{},"existing_candidates"),
    (Fake(baseline=.5,passage=.7),{},"uncertain_without_suppression"),
    (Fake(),{"audit_question_budget":1},"incomplete_observation"),
])
def test_unqualified_pairs_never_dispatch(fake,options,reason):
    r=match(request(recovery_question_budget=6,**options),fake)
    assert r["recovery_requests_attempted"]==0
    assert r["results"][0]["decisions"][0]["evidence_recovery"]["strategy"]==reason


def test_small_batch_and_uncertain_suppressed_recovery():
    req=request(recovery_question_budget=2)
    req=req.model_copy(update={"question_batch":1})
    r=match(req,Fake(baseline=.5))
    assert r["recovery_requests_attempted"]==2
    assert r["recovery_questions_attempted"]==2
    assert r["results"][0]["decisions"][0]["status"]=="uncertain"
    assert not r["results"][0]["matched_requirements"]


@pytest.mark.parametrize("mode,budget",[("off",2),("shadow",2),("shadow_shared",13),("shadow_shared",True)])
def test_invalid_recovery_configuration(mode,budget):
    data=request().model_dump()
    data.update(evidence_mode=mode,recovery_question_budget=budget)
    with pytest.raises(ValidationError):
        MatchRequest.model_validate(data)


def test_jobs_aggregate_recovery_without_double_counting():
    req=request(recovery_question_budget=2,documents=[{"id":str(i),"text":TEXT} for i in range(2)])
    jobs=Jobs(Fake(),Lock())
    try:
        key=jobs.submit(req)["job_id"]
        deadline=time.monotonic()+3
        while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert jobs.status(key)["status"]=="completed"
        r=jobs.result(key)
        assert r["requests"]==6
        assert r["evidence_requests_attempted"]==4
        assert r["evidence_questions_attempted"]==14
        assert r["recovery_requests_attempted"]==2
        assert r["recovery_candidate_pairs"]==2
    finally:
        jobs.close()
