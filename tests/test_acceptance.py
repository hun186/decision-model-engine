import json
import httpx
from dme.acceptance import run_acceptance,plans
from dme.core import SystemOneBackend
REV='a'*40
def snapshot(index):return {'name':'fixture H100 metadata','index':index,'measurement':'test-double'}
def backend(valid=True):
    def handler(req):
        if req.method=='GET':
            return httpx.Response(200,json={'models':[{'name':'kev-latest','run':'jaredpalmer/kev-9b@'+(REV if valid else 'b'*40),'device':'cuda','backend':'torch','dtype':'bf16','truncate_states':False}]})
        body=json.loads(req.content)
        return httpx.Response(200,json={'answers':{q:{'type':'noul','noul':.5} for q in body['questions']}})
    return SystemOneBackend('http://127.0.0.1:8008',transport=httpx.MockTransport(handler))
def test_smoke_bundle(tmp_path):
    b=backend()
    try:m=run_acceptance(b,'kev',REV,tmp_path/'out',0,'smoke',1,'unspecified',snapshot=snapshot)
    finally:b.close()
    assert m['status']=='completed' and m['synthetic_gold_only']
    rows=json.loads((tmp_path/'out/smoke-zh.json').read_text())
    assert [x['pairs'] for x in rows]==[40,40,40]
    assert m['scenarios'][0]['document_ids']==['DOC001','DOC002']
def test_bad_identity_refuses_inference(tmp_path):
    b=backend(False)
    try:m=run_acceptance(b,'kev',REV,tmp_path/'out',0,'smoke',1,'unspecified',snapshot=snapshot)
    finally:b.close()
    assert m['status']=='blocked' and not m['scenarios']
    assert not (tmp_path/'out/smoke-zh.json').exists()
def test_scale_caps():
    assert plans('kev','full')[-1][3][-1]==100
    assert plans('clef','full')[-1][3][-1]==64

def test_interrupted_acceptance_is_incomplete(tmp_path,monkeypatch):
    import pytest
    import dme.acceptance as acceptance
    def interrupted(*a,**k):raise KeyboardInterrupt()
    monkeypatch.setattr(acceptance,'run_suite',interrupted)
    b=backend()
    try:
        with pytest.raises(KeyboardInterrupt):run_acceptance(b,'kev',REV,tmp_path/'out',0,'smoke',1,'unspecified',snapshot=snapshot)
    finally:b.close()
    m=json.loads((tmp_path/'out/manifest.json').read_text())
    assert m['status']=='incomplete' and m['error_type']=='KeyboardInterrupt'
    assert m['scenarios'][0]['status']=='interrupted' and m['finished_at']
