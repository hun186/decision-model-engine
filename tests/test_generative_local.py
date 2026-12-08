import copy
import json
from pathlib import Path

import httpx
import pytest

from dme.core import MatchRequest
from dme.generative import ChatDecisionBackend
from dme.generative_adaptive import run as run_d
from dme.generative_local import run, local_context, verdict


class Fake:
    name="fake"
    model="test"
    def __init__(self):
        self.local=[]
    def metrics(self,n):
        return {"questions":n,"elapsed_seconds":0.01,"usage":None}
    def decide(self,text,qs):
        return dict.fromkeys(qs,True),self.metrics(len(qs))
    def verify_passages(self,passages,q,targets):
        return dict.fromkeys(targets,True),self.metrics(len(targets))
    def verify_local(self,q,targets):
        self.local.append(targets)
        result={}
        for k,t in targets.items():
            if t["target"]=="不相關。":
                result[k]={"topic":"no","support":"yes"}
            elif t["target"]=="第一段。":
                result[k]={"topic":"yes","support":"yes"}
            else:
                result[k]={"topic":"yes","support":"yes" if len(t["before"])>=4 else "uncertain"}
        return result,self.metrics(len(targets))


def fixture():
    req=MatchRequest.model_validate({"documents":[{"id":"d","text":"第一段。不相關。第三段。"}],
        "requirements":[{"id":"r","title":"t","aspects":[{"id":"a","focus":"f"}]}]})
    b=Fake()
    source=run_d(req,b,method="boolean",verify_batch=5)
    source["input_sha256"]="fixture"
    return req,b,source


def test_adaptive_isolation_preserves_baseline_and_source():
    req,b,source=fixture()
    before=copy.deepcopy(source)
    result=run(req,b,source,input_sha256="fixture",radius=1,max_radius=4,batch=3)
    assert source==before
    assert result["strategy"]=="E"
    assert result["local_candidate_counts"]=={"accepted":2,"rejected":1,"uncertain":0,
        "failed":0,"budget_exhausted":0,"not_attempted":0}
    assert len(b.local)==3
    assert set(b.local[1])==set(b.local[2])=={"t003"}
    assert b.local[0]["t001"]=={"target":"第一段。","before":"","after":"不"}
    assert b.local[0]["t002"]=={"target":"不相關。","before":"。","after":"第"}
    assert result["requests"]==source["requests"]+3
    assert result["local_expanded_requests"]==2
    row=result["results"][0]["decisions"][0]
    assert row["status"]=="relevant"
    assert row["source_passage_evidence"]==before["results"][0]["decisions"][0]["passage_evidence"]
    assert [c["text"] for c in row["passage_evidence"]["evidence_candidates"]]==["第一段。","第三段。"]


def test_fixed_and_budget_distinguish_uncertainty_and_incomplete():
    req,b,source=fixture()
    fixed=run(req,b,source,input_sha256="fixture",mode="fixed",radius=1,max_radius=4)
    assert fixed["local_candidate_counts"]["uncertain"]==1
    assert fixed["evidence_incomplete_pairs"]==0
    b.local.clear()
    capped=run(req,b,source,input_sha256="fixture",radius=1,max_radius=4,max_local_calls=1)
    assert capped["local_candidate_counts"]["budget_exhausted"]==1
    assert capped["evidence_incomplete_pairs"]==1
    assert capped["local_cost"]["requests"]==1
    assert len(b.local)==1


def test_failed_call_counts_without_delivering_targets():
    req,b,source=fixture()
    def broken(*args):
        raise ValueError("private body")
    b.verify_local=broken
    r=run(req,b,source,input_sha256="fixture")
    assert r["evidence_requests_failed"]==1 and r["evidence_failed_pairs"]==1
    assert r["local_candidate_counts"]["failed"]==3
    assert not r["results"][0]["decisions"][0]["passage_evidence"]["evidence_candidates"]
    assert "private body" not in json.dumps(r)


@pytest.mark.parametrize("kind",["hash","model","span","window","incomplete"])
def test_reject_invalid_source_before_inference(kind):
    req,b,source=fixture()
    if kind=="hash":
        source["input_sha256"]="different"
    elif kind=="model":
        source["requested_model"]="different"
    elif kind=="span":
        source["results"][0]["decisions"][0]["passage_evidence"]["evidence_candidates"][0]["text"]="錯"
    elif kind=="window":
        source["results"][0]["decisions"][0]["window_decisions"][0]["char_start"]=1
    else:
        source["evidence_incomplete_pairs"]=1
    with pytest.raises(ValueError):
        run(req,b,source,input_sha256="fixture")
    assert b.local==[]


def test_context_and_verdict():
    assert local_context("甲乙丙丁",1,3,1)=={"target":"乙丙","before":"甲","after":"丁"}
    assert verdict({"topic":"no","support":"uncertain"})=="rejected"
    assert verdict({"topic":"yes","support":"uncertain"})=="uncertain"
    with pytest.raises(ValueError):
        verdict({"topic":True,"support":"yes"})


@pytest.mark.parametrize("content,valid",[
    ('{"t001":{"topic":"yes","support":"uncertain"}}',True),
    ('{"t001":{"topic":true,"support":"yes"}}',False),
    ('{"t001":{"topic":"yes","support":"yes","extra":1}}',False),
    ('{"other":{"topic":"yes","support":"yes"}}',False),
])
def test_http_local_contract(content,valid):
    def handler(request):
        data=json.loads(request.content)
        assert data["max_tokens"]==512 and data["reasoning_effort"]=="none"
        assert '"target":"甲。","before":"前","after":"後"' in data["messages"][0]["content"]
        return httpx.Response(200,json={"model":"test","choices":[{"finish_reason":"stop","message":{"content":content}}]})
    b=ChatDecisionBackend("http://127.0.0.1:10100/inference/v1","test",transport=httpx.MockTransport(handler))
    try:
        targets={"t001":{"target":"甲。","before":"前","after":"後"}}
        if valid:
            result,_=b.verify_local({"instructions":"req"},targets)
            assert result["t001"]["support"]=="uncertain"
        else:
            with pytest.raises(ValueError):
                b.verify_local({"instructions":"req"},targets)
    finally:
        b.close()
