import pytest

from dme.context_budget import ContextBudget, observed_context, plan_batches, payload_size


def report(*lengths):
    return {"status":"observed","same_reported_digest":True,"endpoints":[
        {"status":"observed","digest":"a"*64,"loaded":True,
         "loaded_context_length":n,"architecture_context_length":32768,
         "declared_num_ctx":16384} for n in lengths]}


def test_runtime_ceiling_uses_minimum_of_all_observed_limits():
    assert observed_context(report(32000,8192))["context_ceiling"]==8192
    assert observed_context(report(32000))["context_ceiling"]==16384
    r=report(8192,4096)
    r["endpoints"][1]["digest"]="b"*64
    assert observed_context(r)["status"]=="unknown"


@pytest.mark.parametrize("field,value",[
    ("loaded",False),("loaded_context_length",None),
    ("loaded_context_length",True),("declared_num_ctx",0),
    ("architecture_context_length",float("inf"))])
def test_unknown_runtime_metadata_cannot_enable_planning(field,value):
    r=report(8192)
    r["endpoints"][0][field]=value
    assert observed_context(r)["context_ceiling"] is None


def test_greedy_plan_preserves_order_and_counts_utf8_bytes():
    questions={str(i):{"type":"noul","instructions":"證據🚀"*20} for i in range(7)}
    state={"p01":"原文"}
    single=payload_size("test",state,{"0":questions["0"]})
    budget=ContextBudget(2000,0,50,3)
    plan=plan_batches("test",state,questions,budget)
    assert plan["status"]=="planned"
    assert [q for batch in plan["batches"] for q in batch["question_ids"]]==list(questions)
    assert all(len(b["question_ids"])<=3 and b["payload_bytes"]<=1000 for b in plan["batches"])
    assert single>len("證據🚀"*20)
    assert len(plan["batches"])>1


def test_oversized_singleton_blocks_whole_plan_without_partial_dispatch():
    b=ContextBudget(1000,100,60,20)
    p=plan_batches("test","state",{"a":{"instructions":"short"},
                                "b":{"instructions":"字"*500}},b)
    assert p["status"]=="blocked"
    assert p["blocking_question_id"]=="b" and p["batches"]==[]


@pytest.mark.parametrize("args",[(True,0,50,20),(1000,900,50,20),
    (1000,-1,50,20),(1000,0,91,20),(1000,0,50,True)])
def test_invalid_budget_rejected(args):
    with pytest.raises(ValueError):
        ContextBudget(*args)
