import time
from threading import Lock

from dme.chunks import Chunk
from dme.core import MatchRequest, match
from dme.jobs import Jobs
from dme.shadow_evidence import refine_grouped, audit_windows
from dme.evidence_probe import source_passages


class Fake:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True
    def predict(self,state,questions):
        return dict.fromkeys(questions,.95)
    def predict_typed(self,state,questions):
        out = {}
        for k,q in questions.items():
            if q["type"]=="choice":
                keys=list(q["criteria"])
                winner=next((key for key in keys if "命中" in state.get(key,"")),"none")
                out[k]={"type":"choice","choice":winner,"confidence":1.,
                        "probabilities":{key:float(key==winner) for key in keys}}
            else:
                out[k]={"type":"noul","noul":.95 if (any("命中" in x for x in state.values()) if k=="overall" else "命中" in state[k]) else .05}
        return out


TEXT="🚀命中。\n"+"其他。"*25+"\n再次命中。"

def test_grouped_covers_27_passages_and_preserves_offsets():
    assert len(source_passages(TEXT))==27
    r=refine_grouped(Fake(),Chunk(10,10+len(TEXT),TEXT),"test",threshold=.8,
                     question_batch=10,question_budget=31)
    assert r["coverage"]=="all_passage_groups_checked"
    assert r["passages_checked"]==27 and r["passages_not_checked"]==0
    assert r["questions_attempted"]==31
    assert len(r["group_results"])==2
    assert len(r["evidence_candidates"])==2
    for c in r["evidence_candidates"]:
        assert c["text"]==TEXT[c["char_start"]-10:c["char_end"]-10]


def test_budget_partial_not_full_even_with_candidates():
    r=audit_windows(Fake(),[(.95,Chunk(0,len(TEXT),TEXT))],"test",threshold=.8,
                    question_batch=10,max_windows=1,question_budget=27,grouped=True)
    assert r["coverage"]=="partial_window_audit"
    assert r["windows_completed"]==0
    assert r["questions_attempted"]==27
    assert r["status"]=="candidate_found"
    assert r["window_results"][0]["passages_not_checked"]==2


def test_small_budget_reduces_group_size():
    r=refine_grouped(Fake(),Chunk(0,len(TEXT),TEXT),"test",threshold=.8,
                     question_batch=10,question_budget=4)
    assert r["passages_checked"]==2
    assert r["questions_attempted"]==4
    assert r["passages_not_checked"]==25


def test_failure_stops_window_without_false_coverage():
    class Broken(Fake):
        def predict_typed(self,state,questions):
            if len(state)<25:
                raise RuntimeError("private")
            return super().predict_typed(state,questions)
    r=audit_windows(Broken(),[(.95,Chunk(0,len(TEXT),TEXT))],"test",threshold=.8,
                    question_batch=100,max_windows=1,question_budget=31,grouped=True)
    assert r["windows_failed"]==1 and r["windows_completed"]==0
    assert r["coverage"]=="partial_window_audit"
    assert r["window_results"][0]["passages_checked"]==25
    assert r["questions_attempted"]==31
    assert len(r["evidence_candidates"])==1


def request():
    return MatchRequest.model_validate({"documents":[{"id":"1","text":TEXT},{"id":"2","text":TEXT}],
        "requirements":[{"id":"r","title":"test","aspects":[{"id":"a","focus":"test"}]}],
        "evidence_mode":"shadow_grouped","audit_question_budget":31})


def test_core_and_jobs_grouped_integration():
    req=request()
    result=match(req,Fake())
    assert result["evidence_mode"]=="shadow_grouped"
    assert result["evidence_questions_attempted"]==62
    assert result["evidence_incomplete_pairs"]==0
    assert all(x["decisions"][0]["status"]=="relevant" for x in result["results"])
    jobs=Jobs(Fake(),Lock())
    try:
        key=jobs.submit(req)["job_id"]
        deadline=time.monotonic()+3
        while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert jobs.status(key)["status"]=="completed"
        assert jobs.result(key)["evidence_questions_attempted"]==62
    finally:
        jobs.close()


def test_partial_negative_group_counts_as_audited_not_complete():
    class Negative(Fake):
        def predict(self,state,questions):
            return dict.fromkeys(questions,.05)
    req=request().model_copy(update={"audit_question_budget":27,"audit_negative_percent":100})
    result=match(req,Negative())
    assert result["evidence_negative_pairs_audited"]==2
    assert result["evidence_negative_pairs_with_candidates"]==2
    assert result["evidence_incomplete_pairs"]==2
    for doc in result["results"]:
        row=doc["decisions"][0]
        assert row["status"]=="not_relevant"
        assert row["passage_evidence"]["windows_completed"]==0
        assert row["passage_evidence"]["probes_completed"]==1
