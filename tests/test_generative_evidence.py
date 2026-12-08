import importlib.util
import json
from pathlib import Path

import httpx
import pytest

from dme.core import MatchRequest
from dme.generative import ChatDecisionBackend
from dme.generative_evidence import run

FIXTURE=Path(__file__).resolve().parents[1]/"data"/"DME_PoC_and_Stress40"


class Fake:
    name="synthetic-categorical"
    model="test"
    def __init__(self):
        self.calls=[]
    def decide(self,text,questions):
        self.calls.append(("baseline",len(questions)))
        return dict.fromkeys(questions,False),{"questions":len(questions),"elapsed_seconds":0,"usage":None}
    def select_passages(self,passages,questions,*,joint=False):
        self.calls.append(("joint" if joint else "evidence",len(questions)))
        ids=[next(iter(passages))]
        return {k:{"match":False,"passages":ids} if joint else ids for k in questions},{
            "questions":len(questions),"elapsed_seconds":0,"usage":None}


@pytest.mark.parametrize("strategy,expected",[("two-stage",16),("joint",8)])
def test_actual_fixture_and_gold_evaluator(strategy,expected):
    data=json.loads((FIXTURE/"dme-stress-40.json").read_text(encoding="utf-8-sig"))
    req=MatchRequest.model_validate(data)
    b=Fake()
    report=run(req,b,strategy=strategy)
    assert report["requests"]==len(b.calls)==expected
    assert report["evaluated_window_pairs"]==160
    assert report["selection_window_pairs"]==160
    assert report["match_selection_disagreement_windows"]==160
    assert report["pairs"]==40
    assert report["candidate_pairs"]==40
    assert report["baseline_requests"]==(8 if strategy=="two-stage" else 0)
    assert report["joint_requests"]==(8 if strategy=="joint" else 0)
    assert report["model_usage"]["unknown_calls"]==expected
    for d in report["results"][0]["decisions"]:
        assert d["status"]=="uncertain" and d["score"] is None
        candidates=d["passage_evidence"]["evidence_candidates"]
        assert len(candidates)==4
        assert all(c["text"]==req.documents[0].text[c["char_start"]:c["char_end"]] for c in candidates)
    spec=importlib.util.spec_from_file_location("stress_eval",FIXTURE/"evaluate_stress.py")
    ev=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    metrics=ev.evaluate(data,json.loads((FIXTURE/"dme-stress-40-gold.json").read_text(encoding="utf-8-sig")),report)
    assert metrics["evidence"]["requested"] is True
    assert metrics["evidence"]["character_f1"] is not None
    assert metrics["classification"]["fn"]==20


@pytest.mark.parametrize("joint,raw",[
    (False,'{"q":["p01","p01"]}'),
    (False,'{"q":["p99"]}'),
    (False,'{"q":"p01"}'),
    (True,'{"q":{"match":1,"passages":["p01"]}}'),
    (True,'{"q":{"match":true,"passages":["p99"]}}'),
    (True,'{"q":{"match":true,"passages":[],"score":0.9}}'),
])
def test_invalid_selections_rejected(joint,raw):
    def handler(req):
        data=json.loads(req.content)
        assert data["max_tokens"]==4096
        return httpx.Response(200,json={"model":"test","choices":[{"finish_reason":"stop","message":{"content":raw}}]})
    b=ChatDecisionBackend("http://127.0.0.1:10100/inference/v1","test",transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(ValueError):
            b.select_passages({"p01":"原文。"},{"q":{"instructions":"範圍"}},joint=joint)
    finally:
        b.close()


def test_valid_joint_and_two_stage_http():
    for joint in (False,True):
        expected={"q":{"match":True,"passages":["p01"]} if joint else ["p01"]}
        def handler(req):
            data=json.loads(req.content)
            assert data["reasoning_effort"]=="none"
            assert data["response_format"]=={"type":"json_object"}
            return httpx.Response(200,json={"model":"test","choices":[{"finish_reason":"stop","message":{"content":json.dumps(expected)}}],
                "usage":{"prompt_tokens":100,"completion_tokens":20,"total_tokens":120}})
        b=ChatDecisionBackend("http://127.0.0.1:10100/inference/v1","test",transport=httpx.MockTransport(handler))
        try:
            values,metrics=b.select_passages({"p01":"🚀原文。"},{"q":{"instructions":"範圍"}},joint=joint)
            assert values==expected
            assert metrics["usage"]["total_tokens"]==120
        finally:
            b.close()


def test_overlong_passage_window_rejected_before_any_calls():
    req=MatchRequest.model_validate({"documents":[{"id":"d","text":"甲。"*26}],
        "requirements":[{"id":"r","title":"t","aspects":[{"id":"a","focus":"f"}]}]})
    for strategy in ("joint","two-stage"):
        b=Fake()
        with pytest.raises(ValueError,match="1..25"):
            run(req,b,strategy=strategy)
        assert b.calls==[]
