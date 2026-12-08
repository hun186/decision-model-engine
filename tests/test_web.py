from fastapi.testclient import TestClient
from dme.api import app
def test_demo(monkeypatch):
    monkeypatch.setenv('DME_API_KEY','test-secret')
    monkeypatch.setenv('DME_BACKEND','kev')
    with TestClient(app) as client:
        r=client.get('/demo')
        assert r.status_code==200 and r.headers['cache-control']=='no-store'
        assert '/v1/matches' in r.text and '執行真實比對' in r.text
        data=client.get('/demo/input').json()
        assert len(data['documents'])==32
        assert sum(len(x['aspects']) for x in data['requirements'])==20
        assert 'gold' not in data
        assert client.get('/health').json()['model_readiness']=='not_checked'
