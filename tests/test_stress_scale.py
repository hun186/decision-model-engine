import copy
import hashlib

import pytest

from dme.chunks import split_text
from dme.core import MatchRequest
from dme.evidence_probe import source_passages
from dme.native_matrix import evaluate_stress, run_model, validate_fixture
from dme.stress_scale import fixture, request_shards, run_sharded


class Fake:
    name="kev-systemone"
    model="test"
    max_questions=100

    def predict(self,state,questions):
        return dict.fromkeys(questions,.9)

    def predict_typed(self,state,questions):
        return {k:({"type":"noul","noul":.9} if q["type"]=="noul" else
                   {"type":"choice","choice":"none","confidence":1.,
                    "probabilities":{v:float(v=="none") for v in q["criteria"]}})
                for k,q in questions.items()}


class NoGpu:
    def __enter__(self):
        return self
    def __exit__(self,*args):
        pass
    def report(self):
        return {"status":"unavailable","gpus":{}}


@pytest.mark.parametrize("size",[100,200])
def test_fixture_labels_and_original_audit_envelope(size):
    data,gold=fixture(size)
    assert (data,gold)==fixture(size)
    req=validate_fixture(data,gold)
    text=data["documents"][0]["text"]
    assert hashlib.sha256(text.encode()).hexdigest()==gold["sha256"]
    assert len(data["requirements"])==len(gold["labels"])==size
    assert sum(bool(v) for v in gold["labels"].values())==size//2
    assert len({r["title"] for r in data["requirements"]})==size
    assert len({r["raw_text"] for r in data["requirements"]})==size
    windows=split_text(text,req.chunk_chars,req.chunk_overlap)
    assert req.chunk_overlap==0
    assert "".join(w.text for w in windows)==text
    spans=[(w.start+p.start,w.start+p.end) for w in windows for p in source_passages(w.text)]
    assert len(windows)<=4
    assert all(1<=len(source_passages(w.text))<=25 for w in windows)
    assert len(spans)+2*len(windows)<=108
    for candidates in gold["labels"].values():
        for c in candidates:
            assert text[c["char_start"]:c["char_end"]]==c["text"]
            assert any(a<=c["char_start"]<c["char_end"]<=b for a,b in spans)
    assert [len(x.requirements) for x in request_shards(data)]==([100] if size==100 else [100,100])


def test_200_does_not_raise_service_request_cap():
    data,gold=fixture(200)
    with pytest.raises(ValueError):
        MatchRequest.model_validate(data)
    invalid=copy.deepcopy(data)
    invalid["requirements"][-1]=invalid["requirements"][0]
    with pytest.raises(ValueError):
        request_shards(invalid)
    result=run_sharded({**data,"question_batch":100,"evidence_mode":"off"},Fake())
    assert result["benchmark_request_shards"]==[100,100]
    assert result["pairs"]==200
    assert result["requests"]==2*result["results"][0]["window_count"]
    assert result["evaluated_window_pairs"]==200*result["results"][0]["window_count"]
    m=evaluate_stress(data,gold,result)
    assert m["classification"]["tp"]==100
    assert m["classification"]["fp"]==100


def test_original_and_shared_compare_same_complete_work():
    data,gold=fixture(100)
    rows=[]
    run_model(data,gold,Fake(),batches=[],quality_batches=[100],repeat=1,quality_repeat=1,
              quality_modes=["shadow_audit","shadow_shared"],monitor=NoGpu,
              inspect=lambda b:{"digest":"a"*64,"quantization":"BF16","loaded":True},
              save=rows.append)
    original,shared=rows
    assert original["status"]==shared["status"]=="completed"
    assert original["quality_mode"]=="shadow_audit"
    assert shared["quality_mode"]=="shadow_shared"
    assert original["cost"]["max_actual_batch"]==shared["cost"]["max_actual_batch"]==100
    assert original["cost"]["validated_questions"]==shared["cost"]["validated_questions"]
    assert shared["cost"]["attempted_calls"]<original["cost"]["attempted_calls"]
    assert shared["metrics"]["classification"]==original["metrics"]["classification"]
    assert shared["metrics"]["evidence"]==original["metrics"]["evidence"]
    assert shared["original_audit_comparison"]=={"verdict_agreement":1.0,
        "max_abs_score_delta":0.0,"exact_evidence_set_agreement":1.0}


def test_quality_modes_reject_invalid_plan():
    data,gold=fixture(100)
    with pytest.raises(ValueError,match="invalid quality modes"):
        run_model(data,gold,Fake(),batches=[],quality_batches=[],repeat=1,quality_repeat=1,
                  quality_modes=["shadow_audit","shadow_audit"],
                  inspect=lambda b:{"digest":"a"*64,"loaded":True})
