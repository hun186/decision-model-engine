import pytest
from dme.core import MatchRequest, match
from dme.shadow_evidence import MAX_SHADOW_PAIRS

TEXT = "風電工程已開工。\n資料中心增加供電。\n農田維持原有灌溉。"


def request(text=TEXT, **kwargs):
    return MatchRequest.model_validate({
        "documents": [{"id": "d", "text": text}],
        "requirements": [{"id": "r", "title": "能源",
                          "aspects": [{"id": "a", "focus": "能源", "units": ["甲組"]},
                                      {"id": "b", "focus": "農業新增工程"}]}],
        "question_batch": 2, **kwargs})


class Fake:
    name = "synthetic"
    max_questions = 2
    def __init__(self):
        self.calls = 0
    def predict(self, state, questions):
        return {k: .95 if "蒐集面向：能源" in q["instructions"] else .05
                for k, q in questions.items()}
    def predict_typed(self, state, questions):
        self.calls += 1
        assert isinstance(state, dict)
        assert len(questions) <= 2
        return {k: ({"type": "choice", "choice": "p01", "confidence": .9,
                     "probabilities": {"p01": .9, "p02": .06, "p03": .02, "none": .02}}
                    if q["type"] == "choice" else
                    {"type": "noul", "noul": .05 if k == "p03" else .95})
                for k, q in questions.items()}


def test_shadow_preserves_verdict_and_multiple_source_spans():
    baseline = match(request(), Fake())
    fake = Fake()
    result = match(request(evidence_mode="shadow"), fake)
    a,b = result["results"][0]["decisions"]
    original = baseline["results"][0]["decisions"]
    assert {k:v for k,v in a.items() if k not in ("passage_evidence", "evidence_diagnostics")} == original[0]
    assert {k:v for k,v in b.items() if k not in ("passage_evidence", "evidence_diagnostics")} == original[1]
    evidence = a["passage_evidence"]
    assert evidence["status"] == "candidate_found"
    assert evidence["best_choice"]["choice"] == "p01"
    assert len(evidence["evidence_candidates"]) == 2
    for c in evidence["evidence_candidates"]:
        assert c["text"] == TEXT[c["char_start"]:c["char_end"]]
    assert b["passage_evidence"]["status"] == "skipped_baseline_negative"
    assert result["evidence_questions_attempted"] == 5
    assert result["evidence_requests_attempted"] == fake.calls == 3
    assert result["requests"] == baseline["requests"] + 3
    assert result["evaluated_window_pairs"] == baseline["evaluated_window_pairs"]


def test_shadow_failure_never_changes_baseline():
    class Broken(Fake):
        def predict_typed(self, state, questions):
            raise RuntimeError("private")
    r = match(request(evidence_mode="shadow"), Broken())
    a = r["results"][0]["decisions"][0]
    assert a["status"] == "relevant"
    assert a["units"] == ["甲組"]
    assert a["passage_evidence"]["status"] == "failed"
    assert a["passage_evidence"]["evidence_candidates"] == []
    assert r["evidence_failed_pairs"] == 1
    assert r["evidence_requests_attempted"] == 1


def test_probe_cap_skip_visible():
    r = match(request("句子。" * 26, evidence_mode="shadow"), Fake())
    a = r["results"][0]["decisions"][0]
    assert a["passage_evidence"]["status"] == "skipped_probe_limits"
    assert r["evidence_requests_attempted"] == 0


def test_shadow_pair_budget_rejected_before_inference():
    data = request(evidence_mode="shadow").model_dump()
    data["documents"] = [{"id": str(i), "text": TEXT} for i in range(100)]
    data["requirements"][0]["aspects"] = [{"id": str(i), "focus": "能源"} for i in range(3)]
    assert 300 > MAX_SHADOW_PAIRS
    with pytest.raises(ValueError, match="shadow evidence pair budget"):
        MatchRequest.model_validate(data)


def test_shadow_window_offsets():
    from dme.chunks import Chunk
    from dme.shadow_evidence import refine
    fake = Fake()
    result = refine(fake, Chunk(12, 12+len(TEXT), TEXT), "能源",
                    threshold=.8, question_batch=2)
    assert result["window_start"] == 12
    assert all(c["text"] == TEXT[c["char_start"]-12:c["char_end"]-12]
               for c in result["evidence_candidates"])


def test_async_shadow_counters_across_groups():
    from dme.jobs import Jobs
    from threading import Lock
    import time
    data = request(evidence_mode="shadow").model_dump()
    data["documents"] = [{"id":str(i), "text":TEXT} for i in range(2)]
    q = Jobs(Fake(), Lock())
    try:
        key = q.submit(MatchRequest.model_validate(data))["job_id"]
        deadline = time.monotonic()+3
        while time.monotonic()<deadline and q.status(key)["status"] not in {"completed","failed","cancelled"}:
            time.sleep(.01)
        assert q.status(key)["status"] == "completed"
        result = q.result(key)
        assert result["evidence_requests_attempted"] == 6
        assert result["evidence_questions_attempted"] == 10
        assert result["evidence_failed_pairs"] == 0
        assert result["requests"] == 8
    finally:
        q.close()
