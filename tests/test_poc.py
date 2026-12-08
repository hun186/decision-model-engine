import json
from pathlib import Path
import httpx,pytest
from dme.core import SystemOneBackend,MatchRequest,match,compile_questions
from dme.benchmark import evaluate
ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'demo/input.json').read_text(encoding='utf-8'))
GOLD=json.loads((ROOT/'demo/gold.json').read_text(encoding='utf-8'))

@pytest.mark.parametrize('provider',['kev','clef'])
@pytest.mark.parametrize('batch',[1,5,10,20])
def test_contract(provider,batch):
    req=MatchRequest.model_validate({**DATA,'question_batch':batch})
    rows=compile_questions(req.requirements)
    by_text={d.text:d.id for d in req.documents}; ids={qid:(r.id,a.id) for qid,r,a,_ in rows}
    calls=[]
    def handler(request):
        assert request.url.path=='/v1/systemone'
        payload=json.loads(request.content); calls.append(payload)
        assert payload['model']==('kev-latest' if provider=='kev' else 'clef-flash')
        assert len(payload['questions'])<=batch
        gold=GOLD[by_text[payload['state']]]
        return httpx.Response(200,json={'answers':{q:{'type':'noul','noul':.95 if ids[q][1] in gold.get(ids[q][0],[]) else .05} for q in payload['questions']}})
    backend=SystemOneBackend('http://127.0.0.1:8008',provider=provider,transport=httpx.MockTransport(handler))
    try: result=match(req,backend)
    finally: backend.close()
    assert result['pairs']==640
    assert len(calls)==32*((20+batch-1)//batch)
    assert evaluate(result,GOLD)['precision']==evaluate(result,GOLD)['recall']==1

@pytest.mark.parametrize('payload',[{'answers':{}},{'truncated':True,'answers':{'q':{'type':'noul','noul':.9}}},{'answers':{'q':{'type':'noul','noul':1.1}}},{'answers':{'q':{'type':'noul','noul':True}}}])
def test_invalid_response(payload):
    b=SystemOneBackend('http://localhost:8008',transport=httpx.MockTransport(lambda _:httpx.Response(200,json=payload)))
    try:
        with pytest.raises(ValueError): b.predict('text',{'q':{'type':'noul'}})
    finally: b.close()

def test_duplicate_document_rejected():
    with pytest.raises(ValueError): MatchRequest.model_validate({**DATA,'documents':[DATA['documents'][0]]*2})

def test_remote_http_rejected():
    with pytest.raises(ValueError): SystemOneBackend('http://example.com')

def test_clef_batch_limit():
    b=SystemOneBackend('http://localhost:8009',provider='clef')
    try:
        with pytest.raises(ValueError): match(MatchRequest.model_validate({**DATA,'question_batch':65}),b)
    finally: b.close()

def test_uncertain_never_routes_units():
    class Stub:
        name='test-double'
        max_questions=100
        def predict(self,state,questions): return dict.fromkeys(questions,.5)
    r=match(MatchRequest.model_validate({**DATA,'documents':DATA['documents'][:1]}),Stub())
    assert all(x['status']=='uncertain' and x['units']==[] for x in r['results'][0]['decisions'])

def test_api_auth_and_match(monkeypatch):
    from fastapi.testclient import TestClient
    from dme.api import app
    monkeypatch.setenv('DME_API_KEY','test-secret')
    monkeypatch.setenv('DME_BACKEND','kev')
    class Stub:
        name='test-double'
        max_questions=100
        def predict(self,state,questions): return dict.fromkeys(questions,.9)
    with TestClient(app) as client:
        real=app.state.backend
        app.state.backend=Stub()
        try:
            body={**DATA,'documents':DATA['documents'][:1]}
            assert client.post('/v1/matches',json=body).status_code==401
            r=client.post('/v1/matches',json=body,headers={'Authorization':'Bearer test-secret'})
            assert r.status_code==200 and r.json()['requests']==2
        finally: app.state.backend=real
