import base64
import io
import json
import httpx
import pytest
from PIL import Image
from dme import d3_acceptance as a
from dme.core import SystemOneBackend


def run(fault=None):
    calls=[]
    def handler(req):
        assert req.url.host=="127.0.0.1"
        if req.url.path=="/api/version":return httpx.Response(200,json={"version":"0.40.9"})
        assert req.url.path=="/v1/systemone"
        body=json.loads(req.content);calls.append(body)
        q=body["questions"]
        if "images" not in body:
            fruit="apple" if "apple" in body["state"] else "pear"
            return httpx.Response(200,json={"answers":{
                "apple":{"type":"noul","noul":.9 if fruit=="apple" else .1},
                "fruit":{"type":"choice","choice":fruit,"confidence":.9,
                         "probabilities":{"apple":.9 if fruit=="apple" else .1,"pear":.9 if fruit=="pear" else .1}}}})
        assert len(body["images"])==1
        if len(q)==16:
            if fault=="truncated":return httpx.Response(200,json={"truncated":True,"answers":{}})
            if fault=="http":return httpx.Response(503)
            return httpx.Response(200,json={"answers":{k:{"type":"noul","noul":.1} for k in q}})
        with Image.open(io.BytesIO(base64.b64decode(body["images"][0]))) as im:
            color="red" if im.getpixel((128,128))[0]>200 else "blue"
        if fault=="ignored_image":color="red"
        return httpx.Response(200,json={"answers":{k:{"type":"noul","noul":.9 if k==color else .1} for k in q}})
    count=0
    def inspect(b):
        nonlocal count
        count+=1
        if fault=="missing":raise ValueError("missing tag")
        return {"digest":("b" if count>1 and fault=="changed" else "a")*64}
    b=SystemOneBackend("http://127.0.0.1:11434",provider="d3",model="d3:2b-q8_0",
        benchmark_d3=True,transport=httpx.MockTransport(handler))
    try:return a.run_model(b,inspect=inspect),calls
    finally:b.close()


def test_acceptance_five_requests_and_contrasting_pixels():
    result,calls=run()
    assert result["status"]=="passed" and result["identity_verified"]
    assert len(calls)==5 and len(result["checks"])==5
    assert calls[0]["questions"]==calls[1]["questions"]
    assert calls[2]["questions"]==calls[3]["questions"]
    assert calls[2]["state"]==calls[3]["state"] and calls[2]["images"]!=calls[3]["images"]
    assert len(calls[4]["questions"])==16
    assert result["checks"][-1]["control_matches"] is None


@pytest.mark.parametrize("fault,status",[
    ("ignored_image","control_mismatch"),("truncated","contract_failed"),
    ("http","contract_failed"),("changed","identity_unverified"),("missing","blocked")])
def test_acceptance_failure_not_promoted(fault,status):
    result,calls=run(fault)
    assert result["status"]==status
    if fault=="missing":assert not calls
    else:assert len(calls)==5
    if fault=="http":assert result["checks"][-1]["http_status"]==503


def test_nonlocal_scope_rejected_before_output(tmp_path):
    out=tmp_path/"out"
    with pytest.raises(SystemExit):
        a.main(["--url","http://192.168.0.1:11434","--out",str(out)])
    assert not out.exists()


def test_lan_acceptance_cli_passes_explicit_benchmark_flag(tmp_path,monkeypatch):
    seen=[]
    class Backend:
        def __init__(self,url,**kwargs):
            seen.append((url,kwargs))
        def close(self):pass
    monkeypatch.setattr(a,"SystemOneBackend",Backend)
    monkeypatch.setattr(a,"run_model",lambda b:{"model":"d3:2b-q8_0","status":"passed"})
    out=tmp_path/"out"
    assert a.main(["--url","192.168.0.134:11434","--trusted-lan-http","--out",str(out)])==0
    assert seen[0][0]=="http://192.168.0.134:11434"
    assert seen[0][1]["benchmark_trusted_lan_http"] is True
    assert json.loads((out/"acceptance.json").read_bytes())["endpoint_transport"]=="trusted_lan_http"
