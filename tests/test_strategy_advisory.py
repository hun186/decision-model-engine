import pytest
from dme.core import MatchRequest
from dme.strategy_advisory import advise_strategy


def req(text,aspects,mode="shadow_audit",**options):
    return MatchRequest.model_validate({
        "documents":[{"id":"d","text":text}],
        "requirements":[{"id":"r","title":"t","aspects":[
            {"id":str(i),"focus":"f"} for i in range(aspects)]}],
        "evidence_mode":mode,**options})


@pytest.mark.parametrize("n,aspects,expected",[
    (25,1,"shadow_audit"),(25,2,"shadow_shared"),
    (26,1,"shadow_grouped"),(26,2,"shadow_shared_grouped")])
def test_structural_recommendation(n,aspects,expected):
    r=req("甲。"*n,aspects)
    before=r.model_dump()
    a=advise_strategy(r)
    assert a["recommended_mode"]==expected
    assert a["documents"][0]["full_grouped_questions_per_pair"]==n+2*((n+24)//25)
    assert a["automatic_activation"] is False
    assert r.model_dump()==before


@pytest.mark.parametrize("mode",["off","shadow"])
def test_scope_is_not_automatically_expanded(mode):
    a=advise_strategy(req("甲。"*26,2,mode))
    assert a["recommended_mode"]==mode
    assert a["reason"]=="preserve_explicit_scope"


def test_no_hidden_budget_increase_and_partial_coverage():
    a=advise_strategy(req("甲。"*27,2,audit_question_budget=27,
                          recovery_question_budget=6))
    assert a["audit_question_budget"]==27
    assert a["recovery_question_budget"]==6
    assert a["documents"][0]["full_grouped_questions_per_pair"]==31
    assert a["documents"][0]["full_structural_coverage_possible"] is False


def test_chunked_and_empty_windows_are_explicit():
    a=advise_strategy(req("甲。"*1600,1,document_mode="chunked",
                          chunk_chars=1000,chunk_overlap=100,audit_max_windows=1))
    assert a["documents"][0]["window_count"]>1
    assert a["documents"][0]["full_window_budget_possible"] is False
    a=advise_strategy(req("  ",1))
    assert a["documents"][0]["empty_windows"]==1
    assert a["documents"][0]["full_structural_coverage_possible"] is False
