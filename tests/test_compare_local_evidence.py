import copy
import hashlib
import importlib.util
from pathlib import Path

import pytest

FIXTURE=Path(__file__).resolve().parents[1]/"data"/"DME_PoC_and_Stress40"


@pytest.fixture
def compare(monkeypatch):
    monkeypatch.syspath_prepend(str(FIXTURE))
    spec=importlib.util.spec_from_file_location("compare_local",FIXTURE/"compare_local_evidence.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.compare


def inputs():
    text="甲。乙。"
    data={"documents":[{"id":"d","text":text}]}
    a={"char_start":0,"char_end":2,"text":"甲。"}
    b={"char_start":2,"char_end":4,"text":"乙。"}
    gold={"document_id":"d","sha256":hashlib.sha256(text.encode()).hexdigest(),"labels":{"r":[a]}}
    decision={"requirement_id":"r","aspect_id":"overall","status":"relevant","score":None,
              "window_decisions":[{"char_start":0,"char_end":4,"match":True}],
              "passage_evidence":{"status":"candidate_found","coverage":"positive-windows",
                                  "evidence_candidates":[a,b]}}
    source={"strategy":"D","evidence_mode":"categorical_boolean","input_sha256":"input",
            "requested_model":"test","pairs":1,"requests":2,"elapsed_seconds":1,
            "results":[{"document_id":"d","matched_requirements":["r"],"decisions":[decision]}]}
    refined=copy.deepcopy(source)
    refined.update(strategy="E",evidence_mode="categorical_local",source_result_sha256="source",
                   source_evidence_mode="categorical_boolean",local_cost={"requests":1},
                   source_cost={"requests":2},local_candidate_counts={"accepted":1,"rejected":1},
                   evidence_incomplete_pairs=0)
    d=refined["results"][0]["decisions"][0]
    d["source_passage_evidence"]=copy.deepcopy(d["passage_evidence"])
    d["passage_evidence"]["evidence_candidates"]=[a]
    return data,gold,source,refined


def test_removed_noise_and_retained_gold(compare):
    data,gold,source,refined=inputs()
    r=compare(data,gold,source,refined,source_sha256="source")
    assert r["removed_candidates"]==1
    assert r["removed_non_gold_chars"]==2
    assert r["removed_gold_chars"]==0
    assert r["gold_overlap_retention"]==1
    assert r["evidence_f1_delta"]==pytest.approx(1/3)
    assert r["incremental_cost"]=={"requests":1}


@pytest.mark.parametrize("kind",["hash","class","new_span","source_trace","window"])
def test_reject_changed_source_or_added_evidence(compare,kind):
    data,gold,source,refined=inputs()
    d=refined["results"][0]["decisions"][0]
    if kind=="hash":
        refined["source_result_sha256"]="bad"
    elif kind=="class":
        d["status"]="uncertain"
        refined["results"][0]["matched_requirements"]=[]
    elif kind=="new_span":
        d["passage_evidence"]["evidence_candidates"]=[{"char_start":0,"char_end":4,"text":"甲。乙。"}]
    elif kind=="source_trace":
        d["source_passage_evidence"]["coverage"]="bad"
    else:
        d["window_decisions"][0]["match"]=False
    with pytest.raises(ValueError):
        compare(data,gold,source,refined,source_sha256="source")
