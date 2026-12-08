from fastapi.testclient import TestClient
import pytest
from dme.api import app
from dme.core import MatchRequest,Requirement,Aspect,RAW_FOCUS,compile_questions,match
from dme.excel_io import workbook_from_request

RAW='去年港區公共交通需求增加。請蒐集新航線及運輸服務變動。交通部門追蹤班次；工程部門掌握碼頭建設；綜合部門研析彼此影響。'
def requirement(**kwargs):
    return Requirement(id='r',title='原始要項',raw_text=RAW,aspects=[Aspect(id='overall',focus=RAW_FOCUS)],**kwargs)
def request(r):
    return MatchRequest(documents=[{'id':'d','text':'港務公司公告新航線。'}],requirements=[r])
def test_preserves_original_and_date():
    r=requirement(reference_date='2026-12-08')
    q=compile_questions([r])[0][3]['instructions']
    assert q.endswith(RAW) and '2026-12-08' in q
    assert compile_questions([r],'en')[0][3]['instructions'].endswith(RAW)
    assert '未提供' in compile_questions([requirement()])[0][3]['instructions']
def test_no_invented_routing():
    class Stub:
        name='test-double'
        max_questions=100
        def predict(self,state,questions):return dict.fromkeys(questions,.99)
    r=match(request(requirement()),Stub())['results'][0]['decisions'][0]
    assert r['status']=='relevant' and r['units']==[]
    assert r['requirement_mode']=='raw_direct' and r['routing_status']=='not_compiled'
def test_reject_raw_with_inferred_units():
    with pytest.raises(ValueError):
        Requirement(id='r',title='原文',raw_text=RAW,aspects=[Aspect(id='overall',focus=RAW_FOCUS,units=['甲'])])
def test_excel_refuses_source_loss():
    with pytest.raises(ValueError):workbook_from_request(request(requirement()))
def test_raw_compile_api(monkeypatch):
    monkeypatch.setenv('DME_API_KEY','fixture')
    monkeypatch.setenv('DME_BACKEND','kev')
    auth={'Authorization':'Bearer fixture'}
    with TestClient(app) as c:
        body={'text':RAW,'mode':'raw_direct','requirement_id':'REQ1'}
        assert c.post('/v1/requirements/compile',json=body).status_code==401
        r=c.post('/v1/requirements/compile',json=body,headers=auth)
        assert r.status_code==200
        out=r.json()
        assert out['requires_review'] and out['requirements'][0]['raw_text']==RAW
        assert out['source_spans'][0]['char_end']==len(RAW)
        assert not out['requirements'][0]['aspects'][0]['units']
        assert c.post('/v1/requirements/compile',json={'text':RAW},headers=auth).status_code==422
        assert c.post('/v1/requirements/compile',json={**body,'text':'甲'*10001},headers=auth).status_code==422
