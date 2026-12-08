import json
from dme.evidence_probe import build_probe, decode_probe
from dme.evidence_compare import compare

TEXT = "發電。\n供電。\n灌溉。"


def test_object_and_string_have_identical_source():
    obj = build_probe(TEXT, "能源", mode="mixed", state_format="object")
    string = build_probe(TEXT, "能源", mode="mixed", state_format="json_string")
    assert json.loads(string.state) == obj.state
    assert obj.questions == string.questions
    assert obj.candidates == string.candidates


def test_mixed_retains_multiple_passages_and_best_choice():
    probe = build_probe(TEXT, "能源", mode="mixed", state_format="object")
    answers = {
        "overall": {"type": "noul", "noul": .95},
        "p01": {"type": "noul", "noul": .96},
        "p02": {"type": "noul", "noul": .93},
        "p03": {"type": "noul", "noul": .05},
        "evidence": {"type": "choice", "choice": "p01", "confidence": .91,
                     "probabilities": {"p01": .9, "p02": .06, "p03": .02, "none": .02}},
    }
    result = decode_probe(probe, answers)
    assert result["evidence_method"] == "mixed"
    assert [c["passage_id"] for c in result["evidence_candidates"]] == ["p01", "p02"]
    assert result["best_choice"]["choice"] == "p01"
    assert result["choice_in_candidates"] is True
    for c in result["evidence_candidates"]:
        assert c["text"] == TEXT[c["char_start"]:c["char_end"]]


def test_comparison_matrix_and_partial_failures():
    class Fake:
        model = "fake"
        max_questions = 5
        def predict_typed(self, state, questions):
            if isinstance(state, str):
                raise RuntimeError("private error")
            return {key: ({"type": "noul", "noul": .05 if key == "p03" else .95}
                          if q["type"] == "noul" else
                          {"type": "choice", "choice": "p01", "confidence": .9,
                           "probabilities": {"p01": .9, "p02": .06, "p03": .02, "none": .02}})
                    for key, q in questions.items()}
    rows = compare(Fake(), repeat=2)
    assert len(rows) == 12
    assert sum(r["status"] == "completed" for r in rows) == 6
    assert sum(r["status"] == "failed" for r in rows) == 6
    assert "private error" not in json.dumps(rows)
    assert all(r["elapsed_seconds"] >= 0 for r in rows)
