from dme.chunks import Chunk
from dme.core import MatchRequest, match
from dme.evidence_probe import build_probe, decode_probe
from dme.evidence_diagnostics import diagnose_evidence
from dme.shadow_evidence import refine_grouped


TEXT = "🚀甲。乙。丙。"


class Fake:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, overall=.7, passage=.95):
        self.overall = overall
        self.passage = passage

    def predict(self, state, questions):
        return dict.fromkeys(questions, .95)

    def predict_typed(self, state, questions):
        out = {}
        for key, q in questions.items():
            local = key.split("_", 1)[-1]
            if q["type"] == "choice":
                out[key] = {"type": "choice", "choice": "p01", "confidence": 1.,
                            "probabilities": {k: float(k == "p01") for k in q["criteria"]}}
            else:
                score = self.overall if local == "overall" else self.passage if local == "p01" else .1
                out[key] = {"type": "noul", "noul": score}
        return out


def req(mode, **kwargs):
    return MatchRequest.model_validate({
        "documents": [{"id": "d", "text": TEXT}],
        "requirements": [{"id": "r", "title": "test",
                          "aspects": [{"id": "a", "focus": "test"}]}],
        "evidence_mode": mode, **kwargs})


def test_gate_diagnosis_all_audit_modes_preserves_baseline_and_offsets():
    for mode in ("shadow_audit", "shadow_grouped", "shadow_shared"):
        result = match(req(mode), Fake())
        row = result["results"][0]["decisions"][0]
        assert row["status"] == "relevant" and row["score"] == .95
        assert not row["passage_evidence"]["evidence_candidates"]
        d = row["evidence_diagnostics"]
        assert d["outcome"] == "overall_gate_suppression_observed"
        assert d["overall_suppressed_passage_observations"] == 1
        assert d["below_threshold_passage_observations"] == 2
        assert d["baseline_relevant_without_candidates"]
        assert d["complete_window_coverage"]
        window = row["passage_evidence"]["window_results"][0]
        if mode == "shadow_grouped":
            window = window["group_results"][0]
        scores = window["passage_scores"]
        assert len(scores) == 3
        assert TEXT[scores[0]["char_start"]:scores[0]["char_end"]] == "🚀甲。"
        assert scores[0]["gate"] == "overall_below_threshold"


def test_passage_low_candidate_and_incomplete_are_distinct():
    row = match(req("shadow_audit"), Fake(overall=.95, passage=.7))["results"][0]["decisions"][0]
    assert row["evidence_diagnostics"]["outcome"] == "no_passage_above_threshold"
    row = match(req("shadow_shared"), Fake(overall=.95))["results"][0]["decisions"][0]
    assert row["evidence_diagnostics"]["outcome"] == "candidate_found"
    assert row["evidence_diagnostics"]["accepted_passage_observations"] == 1
    row = match(req("shadow_shared", audit_question_budget=1), Fake())["results"][0]["decisions"][0]
    assert row["evidence_diagnostics"]["outcome"] == "coverage_or_observation_incomplete"
    assert row["evidence_diagnostics"]["unobserved_probes"] == 1
    assert not row["evidence_diagnostics"]["complete_window_coverage"]
    row = match(req("off"), Fake())["results"][0]["decisions"][0]
    assert "evidence_diagnostics" not in row


def test_group_offsets_and_partial_coverage_do_not_claim_complete():
    row = refine_grouped(Fake(), Chunk(50, 50+len(TEXT), TEXT), "test",
                         threshold=.8, question_batch=10, question_budget=3)
    assert row["passages_not_checked"] == 2
    assert row["group_results"][0]["passage_scores"][0]["char_start"] == 50
    d = diagnose_evidence("relevant", row)
    assert d["outcome"] == "coverage_or_observation_incomplete"
    assert d["overall_suppressed_passage_observations"] == 1


def test_choice_only_does_not_claim_independent_passage_scores():
    probe = build_probe(TEXT, "test", mode="choice", state_format="object")
    decoded = decode_probe(probe, Fake().predict_typed(probe.state, probe.questions))
    assert "passage_scores" not in decoded
