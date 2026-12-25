from fastapi.testclient import TestClient
from dme.api import app


def test_demo(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    with TestClient(app) as client:
        r0 = client.get('/', follow_redirects=False)
        assert r0.status_code == 307
        assert r0.headers['location'] == '/demo'
        assert r0.headers['cache-control'] == 'no-store'
        assert r0.headers['x-content-type-options'] == 'nosniff'
        assert r0.headers['referrer-policy'] == 'no-referrer'
        assert r0.headers['x-frame-options'] == 'DENY'
        r_follow = client.get('/')
        assert r_follow.status_code == 200 and '/v1/jobs' in r_follow.text
        assert '/' not in client.get('/openapi.json').json()['paths']
        r = client.get('/demo')
        assert r.status_code == 200 and r.headers['cache-control'] == 'no-store'
        assert '/v1/jobs' in r.text and '/v1/screen/jobs' in r.text and '執行真實比對' in r.text
        assert '/v1/requirements/compile' in r.text and '取消任務' in r.text
        assert 'value="auto"' in r.text and 'id="loadsimple"' in r.text and 'id="apimode"' in r.text
        assert 'id="checkruntime"' in r.text and 'id="runtime"' in r.text and '/v1/runtime' in r.text
        assert 'evidence_candidates' in r.text
        assert len(client.get('/demo/scale').json()['documents']) == 44
        assert '【要項' in client.get('/demo/requirements-text').json()['text']
        data = client.get('/demo/input').json()
        assert len(data['documents']) == 32
        assert sum(len(x['aspects']) for x in data['requirements']) == 20
        assert 'gold' not in data
        simple = client.get('/demo/simple')
        assert simple.status_code == 200 and simple.headers['cache-control'] == 'no-store'
        sdata = simple.json()
        assert len(sdata['documents']) == 3 and len(sdata['requirements']) == 2
        assert sdata['document_mode'] == 'auto'
        assert all(set(x.keys()) == {'id', 'text'} for x in sdata['requirements'])
        assert client.get('/health').json()['model_readiness'] == 'not_checked'
