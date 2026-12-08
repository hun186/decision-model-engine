import json
import time
from threading import Lock

import httpx
import pytest
from dme.core import MatchRequest, SystemOneBackend, match
from dme.jobs import Jobs
from dme.model_usage import UsageCollector, observe_call


def request(**kwargs):
    return MatchRequest.model_validate({
        "documents":[{"id":"d","text":"甲。乙。丙。"}],
        "requirements":[{"id":"r","title":"test","aspects":[{"id":"a","focus":"test"}]}],
        "evidence_mode":"shadow_shared","question_batch":20,**kwargs})


def handler(req):
    data=json.loads(req.content)
    answers={}
    for key,q in data["questions"].items():
        if q["type"]=="choice":
            winner=next(iter(q["criteria"]))
            answers[key]={"type":"choice","choice":winner,"confidence":1.,
                          "probabilities":{k:float(k==winner) for k in q["criteria"]}}
        else:
            answers[key]={"type":"noul","noul":.95}
    return httpx.Response(200,json={"answers":answers,
                                  "usage":{"input_tokens":10*len(answers),"output_tokens":0}})


def backend(fn=handler):
    return SystemOneBackend("http://127.0.0.1:11434",transport=httpx.MockTransport(fn))


def test_opt_in_usage_preserves_decisions_and_counts():
    b=backend()
    try:
        old=match(request(),b)
        new=match(request(collect_model_usage=True),b)
        assert old["results"]==new["results"]
        assert "model_usage" not in old
        rows=new["model_usage"]["by_kind"]
        assert rows["baseline"]["input_tokens_reported"]==10
        assert rows["typed"]["input_tokens_reported"]==50
        assert rows["typed"]["output_tokens_reported"]==0
        assert sum(x["attempted_calls"] for x in rows.values())==new["requests"]
        assert sum(x["usage_reported_calls"] for x in rows.values())==2
        assert rows["typed"]["reported_payload_bytes"]>0
        assert rows["typed"]["max_reported_input_tokens"]==50
        assert "model_usage" not in match(request(),b)
    finally:
        b.close()


@pytest.mark.parametrize("usage",[None,{},{"input_tokens":True,"output_tokens":0},
    {"input_tokens":10,"output_tokens":-1},{"input_tokens":10.5,"output_tokens":0}])
def test_unknown_usage_does_not_fail_valid_decisions(usage):
    def send(req):
        payload=handler(req).json()
        payload["usage"]=usage
        return httpx.Response(200,json=payload)
    b=backend(send)
    try:
        r=match(request(collect_model_usage=True),b)
        for row in r["model_usage"]["by_kind"].values():
            assert row["validated_calls"]==1
            assert row["usage_reported_calls"]==0
            assert row["usage_unknown_calls"]==1
        assert r["results"][0]["decisions"][0]["status"]=="relevant"
    finally:
        b.close()


def test_failed_typed_response_does_not_count_reported_tokens_as_validated():
    def send(req):
        data=json.loads(req.content)
        payload=handler(req).json()
        if isinstance(data["state"],dict):
            payload["truncated"]=True
        return httpx.Response(200,json=payload)
    b=backend(send)
    try:
        r=match(request(collect_model_usage=True),b)
        row=r["model_usage"]["by_kind"]["typed"]
        assert row["attempted_calls"]==1
        assert row["failed_calls"]==1 and row["validated_calls"]==0
        assert row["usage_unknown_calls"]==1
        assert row["input_tokens_reported"]==0
        assert r["evidence_failed_pairs"]==1
    finally:
        b.close()


def test_parallel_and_job_aggregation_keep_maxima_and_totals():
    req=request(collect_model_usage=True,
                documents=[{"id":str(i),"text":"甲。乙。丙。"} for i in range(3)])
    b=backend()
    try:
        parallel=match(req,b,document_concurrency=2)
        jobs=Jobs(b,Lock())
        try:
            key=jobs.submit(req)["job_id"]
            deadline=time.monotonic()+3
            while time.monotonic()<deadline and jobs.status(key)["status"] not in {"completed","failed","cancelled"}:
                time.sleep(.01)
            assert jobs.status(key)["status"]=="completed"
            result=jobs.result(key)
            for report in (parallel,result):
                row=report["model_usage"]["by_kind"]["typed"]
                assert row["attempted_calls"]==3
                assert row["input_tokens_reported"]==150
                assert row["max_reported_input_tokens"]==50
                assert report["requests"]==6
        finally:
            jobs.close()
    finally:
        b.close()


def test_collector_scope_is_restored_after_exception():
    c=UsageCollector()
    def fail():
        raise RuntimeError("private")
    with pytest.raises(RuntimeError):
        with c.activate():
            observe_call("m","s",{"q":{}},"baseline",fail,lambda x:x)
    observe_call("m","s",{"q":{}},"baseline",lambda:{"usage":{"input_tokens":3,"output_tokens":0}},lambda x:x)
    row=c.snapshot()["by_kind"]["baseline"]
    assert row["attempted_calls"]==1 and row["failed_calls"]==1
    assert "private" not in str(c.snapshot())


def test_usage_and_envelope_share_actual_physical_call_accounting():
    from dme.context_budget import payload_size
    from dme.core import compile_questions
    from dme.evidence_probe import build_probe
    req=request(collect_model_usage=True)
    b=backend()
    try:
        question=compile_questions(req.requirements)[0][3]
        probe=build_probe(req.documents[0].text,question["instructions"],mode="mixed",state_format="object")
        limit=max(payload_size(b.model,probe.state,{"r000_"+k:v}) for k,v in probe.questions.items())+100
        req=req.model_copy(update={"batch_payload_budget_bytes":limit})
        result=match(req,b)
        rows=result["model_usage"]["by_kind"]
        assert result["requests"]>2
        assert sum(row["attempted_calls"] for row in rows.values())==result["requests"]
        assert rows["typed"]["attempted_questions"]==5
        assert rows["typed"]["max_reported_payload_bytes"]<=limit
        assert result["batch_payload_budget_bytes"]==limit
    finally:
        b.close()
