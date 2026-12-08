import pytest
from dme.evidence_fixture import fixture
from dme.evidence_metrics import evaluate_evidence, validate_gold


def small():
    text = "甲乙。丙丁。其他。"
    data = {"documents":[{"id":"d","text":text}],
            "requirements":[{"id":"r","title":"test","aspects":[{"id":"a","focus":"test"},{"id":"b","focus":"other"}]}]}
    gold = {"d":{"r":{"a":[{"char_start":0,"char_end":3,"text":text[:3]},
                           {"char_start":3,"char_end":6,"text":text[3:6]}],"b":[]}}}
    result = {"pairs":2,"results":[{"document_id":"d","decisions":[
        {"requirement_id":"r","aspect_id":"a","status":"relevant",
         "evidence_candidates":[{"char_start":0,"char_end":9,"text":text}],
         "passage_evidence":{"status":"candidate_found","evidence_candidates":[
             {"char_start":0,"char_end":3,"text":text[:3]},
             {"char_start":0,"char_end":3,"text":text[:3]}]}},
        {"requirement_id":"r","aspect_id":"b","status":"not_relevant"}]}]}
    return data,gold,result


def test_fixture_is_complete_and_exact():
    data,gold=fixture()
    docs,labels=validate_gold(data,gold)
    assert len(docs)==9 and len(labels)==18
    assert sum(len(v) for v in labels.values())==11
    assert labels["negative","energy","wind"]==[]
    assert labels["unicode","energy","power"]


def test_metrics_distinguish_classification_and_span_quality():
    data,gold,result=small()
    baseline=evaluate_evidence(result,data,gold,source="baseline")
    passage=evaluate_evidence(result,data,gold)
    assert baseline["classification"]["f1"]==passage["classification"]["f1"]==1
    assert baseline["character_recall"]==1
    assert baseline["character_precision"]==pytest.approx(6/9)
    assert passage["character_precision"]==1
    assert passage["character_recall"]==.5
    assert passage["span_recall_at_full_coverage"]==.5
    assert passage["predicted_chars"]==3


def test_empty_and_bad_span_integrity():
    data,gold,result=small()
    a=result["results"][0]["decisions"][0]
    a["passage_evidence"]={"status":"failed","evidence_candidates":[]}
    r=evaluate_evidence(result,data,gold)
    assert r["character_recall"]==0 and r["character_precision"] is None
    assert r["positive_pairs_without_overlap"]==1
    a["passage_evidence"]["evidence_candidates"]=[{"char_start":0,"char_end":3,"text":"假的"}]
    with pytest.raises(ValueError,match="does not match source"):
        evaluate_evidence(result,data,gold)


def test_negative_recovery_requires_gold_overlap():
    data,gold,result=small()
    a,b=result["results"][0]["decisions"]
    a["status"]="not_relevant"
    b["passage_evidence"]={"status":"candidate_found","evidence_candidates":[{"char_start":0,"char_end":3,"text":"甲乙。"}]}
    r=evaluate_evidence(result,data,gold)
    assert r["baseline_negative_positive_pairs_with_gold_overlap"]==1
    assert r["negative_pairs_with_evidence"]==1
    assert r["classification"]["recall"]==0


def test_reject_missing_gold_or_result_pairs():
    data,gold,result=small()
    del gold["d"]["r"]["b"]
    with pytest.raises(ValueError,match="gold aspect"):
        evaluate_evidence(result,data,gold)
    data,gold,result=small()
    result["results"][0]["decisions"].pop()
    with pytest.raises(ValueError,match="pair universe"):
        evaluate_evidence(result,data,gold)


def test_recovery_gain_deduplicates_original_and_counts_false_additions():
    from dme.evidence_metrics import evaluate_recovery_gain
    data,gold,result=small()
    a,b=result["results"][0]["decisions"]
    a["evidence_recovery"]={"status":"candidate_found","evidence_candidates":[
        {"char_start":0,"char_end":6,"text":"甲乙。丙丁。"}]}
    b["evidence_recovery"]={"status":"candidate_found","evidence_candidates":[
        {"char_start":6,"char_end":9,"text":"其他。"}]}
    r=evaluate_recovery_gain(result,data,gold)
    assert r["new_predicted_chars"]==6
    assert r["new_gold_overlap_chars"]==3
    assert r["new_non_gold_chars"]==3
    assert r["incremental_character_precision"]==.5
    assert r["new_negative_pairs_with_evidence"]==1
    assert r["positive_pairs_restored"]==0
    assert r["initial"]["classification"]==r["combined"]["classification"]
    assert r["combined"]["character_recall"]==1


def test_recovery_restored_pair_and_no_recovery_are_distinguished():
    from dme.evidence_metrics import evaluate_recovery_gain
    data,gold,result=small()
    a=result["results"][0]["decisions"][0]
    a["passage_evidence"]={"status":"unresolved","evidence_candidates":[]}
    r=evaluate_recovery_gain(result,data,gold)
    assert r["positive_pairs_restored"]==0 and r["incremental_character_precision"] is None
    a["evidence_recovery"]={"status":"candidate_found","evidence_candidates":[
        {"char_start":3,"char_end":6,"text":"丙丁。"}]}
    r=evaluate_recovery_gain(result,data,gold)
    assert r["positive_pairs_restored"]==1
    assert r["new_gold_overlap_chars"]==3
    a["evidence_recovery"]["evidence_candidates"][0]["text"]="錯誤"
    with pytest.raises(ValueError,match="does not match source"):
        evaluate_recovery_gain(result,data,gold)
