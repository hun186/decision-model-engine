import time
from threading import Lock

from dme.chunks import Chunk
from dme.core import MatchRequest, match
from dme.jobs import Jobs
from dme.shared_audit import audit_shared_windows


class Fake:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, baseline=.95, fail_at=None):
        self.baseline = baseline
        self.calls = 0
        self.typed_calls = 0
        self.fail_at = fail_at

    def predict(self, state, questions):
        self.calls += 1
        return dict.fromkeys(questions, self.baseline)

    def predict_typed(self, state, questions):
        self.calls += 1
        self.typed_calls += 1
        if self.typed_calls == self.fail_at:
            raise RuntimeError("private upstream error")
        out = {}
        for key, q in questions.items():
            if q["type"] == "choice":
                out[key] = {"type": "choice", "choice": "p01", "confidence": 1.,
                            "probabilities": {k: float(k=="p01") for k in q["criteria"]}}
            else:
                local = key.split("_", 1)[-1]
                out[key] = {"type": "noul", "noul": .95 if local in ("overall", "p01") else .05}
        return out


def request(mode="shadow_shared", **options):
    return MatchRequest.model_validate({
        "documents": [{"id": "doc", "text": "🚀甲。\n乙。\n丙。"}],
        "requirements": [{"id": f"r{i}", "title": "test",
                          "aspects": [{"id": "a", "focus": "test"}]} for i in range(3)],
        "question_batch": 8, "evidence_mode": mode, **options})


def test_match_shared_matches_independent_synthetic_evidence_and_reduces_calls():
    independent = match(request("shadow_audit"), Fake())
    backend = Fake()
    shared = match(request(), backend)
    assert independent["requests"] == 4
    assert shared["requests"] == backend.calls == 3
    assert shared["evidence_requests_attempted"] == 2
    assert shared["evidence_questions_attempted"] == independent["evidence_questions_attempted"] == 15
    assert shared["evidence_request_accounting"] == "physical_shared_batches"
    assert shared["evidence_incomplete_pairs"] == 0
    assert shared["results"][0]["matched_requirements"] == independent["results"][0]["matched_requirements"]
    for row, old in zip(shared["results"][0]["decisions"], independent["results"][0]["decisions"]):
        assert row["status"] == old["status"] and row["score"] == old["score"]
        assert row["passage_evidence"]["evidence_candidates"] == old["passage_evidence"]["evidence_candidates"]
        assert row["passage_evidence"]["request_accounting"] == "shared_batch_touches"


def test_stress_shape_40_pairs_95_questions_each():
    ranked = []
    for i, count in enumerate((23,24,23,17)):
        text = "甲。" * count
        ranked.append((.95, Chunk(i*1000, i*1000+len(text), text)))
    audits, calls, questions = audit_shared_windows(
        Fake(), [(ranked, "test")]*40, threshold=.8, question_batch=20,
        max_windows=4, question_budget=108)
    assert calls == 190 and questions == 3800
    assert all(a["questions_attempted"] == 95 and a["windows_completed"] == 4 for a in audits)
    assert all(a["evidence_candidates"][-1]["char_start"] == 3000 for a in audits)


def test_negative_sampling_and_failed_shared_batch():
    skipped = match(request(audit_negative_percent=0), Fake(baseline=.05))
    assert skipped["evidence_requests_attempted"] == 0
    assert skipped["evidence_negative_pairs_audited"] == 0
    partial = match(request(audit_negative_percent=100), Fake(baseline=.05, fail_at=1))
    assert partial["evidence_failed_pairs"] == 2
    assert partial["evidence_incomplete_pairs"] == 2
    assert partial["evidence_negative_pairs_audited"] == 1
    assert partial["evidence_negative_pairs_with_candidates"] == 1
    assert all(d["status"] == "not_relevant" for d in partial["results"][0]["decisions"])


def test_budget_and_cap_skip_explicitly():
    budget = match(request(audit_question_budget=4), Fake())
    assert budget["evidence_requests_attempted"] == 0
    assert budget["evidence_incomplete_pairs"] == 3
    assert all(d["passage_evidence"]["window_results"][0]["status"]=="skipped_question_budget"
               for d in budget["results"][0]["decisions"])
    cap = match(request(documents=[{"id":"doc","text":"甲。"*26}]), Fake())
    assert cap["evidence_requests_attempted"] == 0
    assert cap["evidence_incomplete_pairs"] == 3


def test_jobs_aggregate_physical_not_logical_touches():
    req = request(documents=[{"id":str(i),"text":"甲。乙。丙。"} for i in range(2)])
    jobs = Jobs(Fake(), Lock())
    try:
        key = jobs.submit(req)["job_id"]
        deadline = time.monotonic()+3
        while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert jobs.status(key)["status"] == "completed"
        result = jobs.result(key)
        assert result["requests"] == 6
        assert result["evidence_requests_attempted"] == 4
        assert result["evidence_questions_attempted"] == 30
        assert result["evidence_request_accounting"] == "physical_shared_batches"
    finally:
        jobs.close()
