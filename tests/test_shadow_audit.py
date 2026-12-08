import pytest
from dme.chunks import Chunk
from dme.core import MatchRequest, match
from dme.shadow_evidence import audit_windows, sample_negative


class Fake:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True
    def __init__(self):
        self.calls = 0
    def predict(self, state, questions):
        return dict.fromkeys(questions, .05)
    def predict_typed(self, state, questions):
        self.calls += 1
        answers = {}
        for k, q in questions.items():
            if q["type"] == "choice":
                keys = list(q["criteria"])
                answers[k] = {"type": "choice", "choice": keys[0], "confidence": 1.0,
                              "probabilities": {x: float(x == keys[0]) for x in keys}}
            else:
                answers[k] = {"type": "noul", "noul": .95}
        return answers


def test_ranked_windows_preserve_offsets_and_budget():
    backend = Fake()
    ranked = [(.9, Chunk(0, 3, "甲乙。")), (.8, Chunk(10, 13, "丙丁。")),
              (.7, Chunk(20, 23, "戊己。"))]
    result = audit_windows(backend, ranked, "test", threshold=.8, question_batch=2,
                           max_windows=2, question_budget=4)
    assert result["coverage"] == "partial_window_audit"
    assert result["windows_completed"] == 1
    assert result["windows_not_selected"] == 1
    assert result["window_results"][1]["status"] == "skipped_question_budget"
    assert result["questions_attempted"] == 3
    assert result["requests_attempted"] == backend.calls == 2
    assert result["evidence_candidates"][0]["text"] == "甲乙。"


def test_full_window_coverage_and_exact_deduplication():
    ranked = [(.9, Chunk(0, 3, "甲乙。")), (.8, Chunk(0, 3, "甲乙。")),
              (.7, Chunk(10, 13, "丙丁。"))]
    result = audit_windows(Fake(), ranked, "test", threshold=.8, question_batch=100,
                           max_windows=3, question_budget=9)
    assert result["coverage"] == "all_baseline_windows_checked"
    assert result["windows_completed"] == 3
    assert [(c["char_start"], c["char_end"]) for c in result["evidence_candidates"]] == [(0,3),(10,13)]


def test_negative_sampling_is_stable_and_bounded():
    assert not sample_negative("d","r","a",0)
    assert sample_negative("d","r","a",100)
    ids = [str(i) for i in range(100)]
    sampled = {d for d in ids if sample_negative(d,"r","a",10)}
    assert sampled == {d for d in reversed(ids) if sample_negative(d,"r","a",10)}
    assert 0 < len(sampled) < 100


def request(**kwargs):
    return MatchRequest.model_validate({
        "documents": [{"id":"d1","text":"甲乙。"},{"id":"d2","text":"丙丁。"}],
        "requirements": [{"id":"r","title":"test","aspects":[{"id":"a","focus":"test","units":["unit"]}]}],
        "evidence_mode":"shadow_audit","audit_negative_percent":100, **kwargs})


def test_negative_audit_never_changes_baseline_or_routing():
    req = request()
    result = match(req, Fake(), document_concurrency=2)
    assert result["evidence_negative_pairs_audited"] == 2
    assert result["evidence_negative_pairs_with_candidates"] == 2
    assert result["evidence_incomplete_pairs"] == 0
    assert result["evidence_questions_attempted"] == 6
    for doc in result["results"]:
        decision = doc["decisions"][0]
        assert decision["status"] == "not_relevant" and decision["units"] == []
        assert decision["passage_evidence"]["status"] == "candidate_found"
        assert doc["matched_requirements"] == []


def test_budget_skip_is_not_negative_evidence():
    result = match(request(audit_question_budget=1), Fake())
    assert result["evidence_incomplete_pairs"] == 2
    assert result["evidence_negative_pairs_audited"] == 0
    assert result["evidence_questions_attempted"] == 0
    assert result["results"][0]["decisions"][0]["passage_evidence"]["status"] == "incomplete"


def test_audit_job_aggregation():
    import time
    from threading import Lock
    from dme.jobs import Jobs
    jobs = Jobs(Fake(), Lock())
    try:
        key = jobs.submit(request())["job_id"]
        deadline = time.monotonic()+3
        while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert jobs.status(key)["status"] == "completed"
        result = jobs.result(key)
        assert result["evidence_negative_pairs_audited"] == 2
        assert result["evidence_negative_pairs_with_candidates"] == 2
        assert result["evidence_questions_attempted"] == 6
    finally:
        jobs.close()
