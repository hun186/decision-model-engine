import pytest

from dme.evidence_probe import build_probe, decode_probe
from dme.shared_evidence import run_shared_probes


TEXT = "🚀甲。\n乙。\n丙。"
INSTRUCTIONS = ["甲", "乙", "丙"]


class Fake:
    max_questions = 100

    def __init__(self, fail_at=None):
        self.calls = []
        self.fail_at = fail_at

    def predict_typed(self, state, questions):
        self.calls.append((state, questions))
        if len(self.calls) == self.fail_at:
            raise RuntimeError("private upstream error")
        result = {}
        for key, q in questions.items():
            local = key.split("_", 1)[-1]
            target = q["instructions"][0]
            winner = next((k for k, text in state.items() if target in text), "none")
            if q["type"] == "choice":
                result[key] = {"type": "choice", "choice": winner, "confidence": 1.,
                               "probabilities": {k: float(k == winner) for k in q["criteria"]}}
            else:
                result[key] = {"type": "noul", "noul": .95 if local in ("overall", winner) else .05}
        return result


def test_shared_state_packing_preserves_logical_probe_content_and_offsets():
    backend = Fake()
    result = run_shared_probes(backend, TEXT, INSTRUCTIONS, question_batch=8)
    assert result["requests_attempted"] == 2
    assert result["questions_attempted"] == 15
    assert result["probes_failed"] == 0
    assert [len(q) for _, q in backend.calls] == [8, 7]
    sent = {k: v for _, q in backend.calls for k, v in q.items()}
    for i, instruction in enumerate(INSTRUCTIONS):
        probe = build_probe(TEXT, instruction, mode="mixed", state_format="object")
        assert all(state == probe.state for state, _ in backend.calls)
        assert {k: sent[f"r{i:03d}_{k}"] for k in probe.questions} == probe.questions
        expected = decode_probe(probe, Fake().predict_typed(probe.state, probe.questions))
        row = result["results"][i]
        assert row["evidence_candidates"] == expected["evidence_candidates"]
        assert row["overall_score"] == expected["overall_score"]
        assert row["best_choice"] == expected["best_choice"]
        assert row["questions_attempted"] == 5
        for c in row["evidence_candidates"]:
            assert TEXT[c["char_start"]:c["char_end"]] == c["text"]


def test_failed_shared_batch_invalidates_touched_probes_not_unrelated():
    backend = Fake(fail_at=1)
    result = run_shared_probes(backend, TEXT, INSTRUCTIONS, question_batch=8)
    assert result["requests_attempted"] == 2
    assert result["questions_attempted"] == 13
    assert result["probes_failed"] == 2
    assert [r["status"] for r in result["results"]] == ["failed", "failed", "candidate_found"]
    assert all(not r["evidence_candidates"] for r in result["results"][:2])
    assert [r["questions_attempted"] for r in result["results"]] == [5, 3, 5]


def test_bad_answer_does_not_leak_partial_evidence():
    class Malformed(Fake):
        def predict_typed(self, state, questions):
            reply = super().predict_typed(state, questions)
            reply.pop(next(iter(reply)))
            return reply
    result = run_shared_probes(Malformed(), TEXT, INSTRUCTIONS, question_batch=20)
    assert result["probes_failed"] == 3
    assert not any(r["evidence_candidates"] for r in result["results"])


@pytest.mark.parametrize("instructions,batch", [([], 8), (["甲"] * 65, 8), (["甲"], 101), (["甲"], True)])
def test_limits(instructions, batch):
    backend = Fake()
    with pytest.raises(ValueError):
        run_shared_probes(backend, TEXT, instructions, question_batch=batch)
    assert not backend.calls
