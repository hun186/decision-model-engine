import pytest
from dme.evidence_probe import build_probe, decode_probe, validate_answers

TEXT = "風電設施擴建。\n資料中心增加供電。\n農田沒有新增灌溉工程。"

def test_choice_exact_offsets():
    probe = build_probe(TEXT, "是否涉及供電？")
    result = decode_probe(probe, {
        "overall": {"type": "noul", "noul": .95},
        "evidence": {"type": "choice", "choice": "p02",
                     "probabilities": {"p01": .02, "p02": .95, "p03": .02, "none": .01},
                     "confidence": .9}})
    assert len(result["evidence_candidates"]) == 1
    candidate = result["evidence_candidates"][0]
    assert candidate["text"] == TEXT[candidate["char_start"]:candidate["char_end"]]
    assert candidate["text"] == "資料中心增加供電。"

def test_multiple_noul_hits():
    probe = build_probe(TEXT, "是否涉及能源？", mode="multi_noul")
    result = decode_probe(probe, {key: {"type": "noul", "noul": .95 if key != "p03" else .1}
                                 for key in probe.questions})
    assert [x["passage_id"] for x in result["evidence_candidates"]] == ["p01", "p02"]

def test_none_and_contradiction_remain_unresolved():
    probe = build_probe("測試。", "測試")
    for winner, p, overall in [("none", .05, .95), ("p01", .95, .1)]:
        r = decode_probe(probe, {"overall": {"type": "noul", "noul": overall},
            "evidence": {"type": "choice", "choice": winner, "probabilities": {"p01": p, "none": 1-p},
                         "confidence": .8}})
        assert r["evidence_candidates"] == []
        assert r["evidence_status"] == "unresolved"

def test_limit_never_silently_drops_passages():
    with pytest.raises(ValueError, match="candidate limit"):
        build_probe("句子。" * 26, "測試")

@pytest.mark.parametrize("value", [True, float("nan"), -1, 1.1, "0.9", None])
def test_invalid_probability(value):
    with pytest.raises(ValueError):
        validate_answers({"q": {"type": "noul"}}, {"q": {"type": "noul", "noul": value}})

def test_invalid_choice_distribution():
    q = {"x": {"type": "choice", "criteria": {"a": "", "b": ""}}}
    with pytest.raises(ValueError):
        validate_answers(q, {"x": {"type": "choice", "choice": "b",
            "probabilities": {"a": .9, "b": .1}, "confidence": .9}})

def test_single_candidate_has_none_and_unicode_offsets():
    p = build_probe("🚀能源。", "能源")
    assert set(p.questions["evidence"]["criteria"]) == {"p01", "none"}
    assert p.candidates["p01"].end == len("🚀能源。")
