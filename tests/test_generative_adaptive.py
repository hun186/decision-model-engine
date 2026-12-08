import importlib.util
import json
from pathlib import Path

import httpx
import pytest

from dme.core import MatchRequest
from dme.generative import ChatDecisionBackend
from dme.generative_adaptive import run, selection_signals

FIXTURE=Path(__file__).resolve().parents[1]/"data"/"DME_PoC_and_Stress40"


def req():
    return MatchRequest.model_validate({"documents":[{"id":"d","text":"第一段。第二段。"}],
        "requirements":[{"id":f"r{i}","title":f"req{i}","aspects":[{"id":"a","focus":"f"}]} for i in range(3)],
        "question_batch":20,"evidence_mode":"off"})


class Fake:
    name="fake"
    model="mock"
    def __init__(self):
        self.calls=[]
    def metric(self,size):
        return {"questions":size,"elapsed_seconds":0,"usage":None}
    def decide(self,text,qs):
        self.calls.append(("baseline",len(qs)))
        return {k:k!="q0002" for k in qs},self.metric(len(qs))
    def select_passages(self,passages,qs):
        self.calls.append(("selection",len(qs)))
        # Repeated candidate triggers split; single first requirement misses all.
        return {k:([] if len(qs)==1 and k=="q0000" else ["p02"]) for k in qs},self.metric(len(qs))
    def verify_passages(self,passages,question,targets):
        self.calls.append(("verification",len(targets)))
        return {k:k=="p01" for k in targets},self.metric(len(targets))


def test_split_and_recover_empty_positive_without_promoting():
    b=Fake()
    r=run(req(),b,evidence_batch=2,verify_batch=1)
    assert b.calls==[("baseline",3),("selection",2),("selection",1),("selection",1),
                     ("verification",1),("verification",1),("verification",1)]
    assert r["requests"]==7 and r["evidence_requests_attempted"]==6
    assert r["evidence_split_calls"]==1
    assert r["evidence_window_pairs_planned"]==2
    assert r["evidence_window_pairs_completed"]==2
    assert r["evidence_window_pairs_outside_scope"]==1
    a,b,c=r["results"][0]["decisions"]
    assert [x["status"] for x in (a,b,c)]==["relevant","relevant","not_relevant"]
    assert a["passage_evidence"]["evidence_candidates"][0]["text"]=="第一段。"
    assert not b["passage_evidence"]["evidence_candidates"]
    assert c["passage_evidence"]["status"]=="not_requested"
    assert a["passage_evidence"]["window_results"][0]["verification_scope"]=="all_passages"
    assert b["passage_evidence"]["window_results"][0]["verification_scope"]=="selected_only"
    assert r["model_usage"]["unknown_calls"]==7


def test_budget_counts_attempts_and_does_not_deliver_unverified_ids():
    b=Fake()
    r=run(req(),b,evidence_batch=2,max_evidence_calls=1)
    assert r["requests"]==2 and r["evidence_requests_attempted"]==1
    assert r["evidence_incomplete_pairs"]==2
    assert r["evidence_window_pairs_completed"]==0
    assert all(not d["passage_evidence"]["evidence_candidates"] for d in r["results"][0]["decisions"])


def test_boolean_all_windows_independent_evidence_no_promotion():
    b=Fake()
    r=run(req(),b,method="boolean",scope="all-windows",verify_batch=2)
    assert r["requests"]==4 and r["verification_passages_attempted"]==6
    assert r["selection_requirements_attempted"]==0
    negative=r["results"][0]["decisions"][2]
    assert negative["status"]=="not_relevant"
    assert negative["passage_evidence"]["evidence_candidates"][0]["text"]=="第一段。"


def test_failure_counts_and_continues_without_implicit_retry():
    class Broken(Fake):
        def verify_passages(self,passages,question,targets):
            self.calls.append(("verification",len(targets)))
            raise ValueError("sensitive upstream detail")
    b=Broken()
    r=run(req(),b,method="boolean",verify_batch=2)
    assert r["requests"]==3
    assert r["evidence_failed_pairs"]==r["evidence_incomplete_pairs"]==2
    assert r["evidence_requests_failed"]==2
    assert "sensitive upstream detail" not in json.dumps(r)


@pytest.mark.parametrize("batch,calls",[(1,160),(2,80),(5,32),(10,16),(20,8)])
def test_checked_in_stress_batch_sweep(batch,calls):
    data=json.loads((FIXTURE/"dme-stress-40.json").read_text(encoding="utf-8-sig"))
    r=run(MatchRequest.model_validate(data),Fake(),method="selection",scope="all-windows",evidence_batch=batch)
    assert r["baseline_requests"]==8
    assert r["evidence_requests_attempted"]==calls
    assert r["evidence_window_pairs_completed"]==160
    assert r["selection_requirements_attempted"]==160
    assert r["verification_passages_attempted"]==0
    assert r["evidence_split_calls"]==0
    spec=importlib.util.spec_from_file_location("stress_eval",FIXTURE/"evaluate_stress.py")
    ev=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    m=ev.evaluate(data,json.loads((FIXTURE/"dme-stress-40-gold.json").read_text(encoding="utf-8-sig")),r)
    assert m["evidence"]["requested"] is True


def test_signals_are_not_proof_or_negative_filter():
    assert selection_signals({"a":[],"b":[]},{"a":False,"b":False},5)==[]
    assert "all_empty_with_positive_baseline" in selection_signals({"a":[]},{"a":True},5)
    assert "repeated_nonempty_selection" in selection_signals({"a":["p01","p02"],"b":["p02","p01"]},{"a":True,"b":True},5)


@pytest.mark.parametrize("content,valid",[
    ('{"p01":true,"p02":false}',True),
    ('{"p01":1,"p02":false}',False),
    ('{"p01":true}',False),
    ('{"p01":true,"p02":false,"p03":true}',False),
    ('{"p01":true,"p01":false,"p02":false}',False),
])
def test_verify_contract(content,valid):
    def handler(request):
        data=json.loads(request.content)
        assert data["max_tokens"]==512 and data["reasoning_effort"]=="none"
        prompt=data["messages"][0]["content"]
        assert '"target_ids":["p01","p02"]' in prompt
        assert '"p03":"context"' in prompt
        return httpx.Response(200,json={"model":"test","choices":[{"finish_reason":"stop","message":{"content":content}}]})
    b=ChatDecisionBackend("http://127.0.0.1:10100/inference/v1","test",transport=httpx.MockTransport(handler))
    try:
        if valid:
            values,_=b.verify_passages({"p01":"甲","p02":"乙","p03":"context"},{"instructions":"test"},["p01","p02"])
            assert values=={"p01":True,"p02":False}
        else:
            with pytest.raises(ValueError):
                b.verify_passages({"p01":"甲","p02":"乙","p03":"context"},{"instructions":"test"},["p01","p02"])
    finally:
        b.close()
