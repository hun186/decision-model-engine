import json
import sys
import httpx
import pytest
from dme import native_matrix as nm, benchmark_config as bc
from dme.core import SystemOneBackend,configured_backend


def test_d3_explicit_text_adapter_mixed_request_and_baseline():
    calls=[]
    questions={"a":{"type":"noul","instructions":"Does the text mention apples?","criteria":{"true":"yes","false":"no"}},
               "b":{"type":"choice","instructions":"Which fruit?","criteria":{"apple":"apple","pear":"pear"}}}
    def handler(req):
        body=json.loads(req.content)
        calls.append(body)
        assert req.url.path=="/v1/systemone"
        assert set(body)=={"model","state","questions"} and body["model"]=="d3:2b-q8_0"
        assert body["state"]=="An apple is a fruit."
        return httpx.Response(200,json={"answers":{
            k:({"type":"noul","noul":.9} if q["type"]=="noul" else
               {"type":"choice","choice":"apple","probabilities":{"apple":.9,"pear":.1},"confidence":.9})
            for k,q in body["questions"].items()}})
    b=SystemOneBackend("http://127.0.0.1:11434",provider="d3",model="d3:2b-q8_0",benchmark_d3=True,
                       transport=httpx.MockTransport(handler))
    try:
        assert b.name=="d3-systemone" and b.max_questions==16
        assert b.predict_typed("An apple is a fruit.",questions)["b"]["choice"]=="apple"
        assert b.predict("An apple is a fruit.",{"a":questions["a"]})=={"a":.9}
        with pytest.raises(ValueError,match="question count"):
            b.predict_typed("test",{str(i):questions["a"] for i in range(17)})
        assert len(calls)==2
    finally:b.close()


@pytest.mark.parametrize("payload",[
    {"truncated":True,"answers":{"q":{"type":"noul","noul":.9}}},
    {"answers":{"q":{"type":"noul","noul":10**400}}},
    {"answers":{}},
    {"answers":{"q":{"type":"choice","choice":"a"}}},
])
def test_d3_rejects_invalid_typed_answers(payload):
    b=SystemOneBackend("http://127.0.0.1:11434",provider="d3",model="d3:2b",benchmark_d3=True,
        transport=httpx.MockTransport(lambda req:httpx.Response(200,json=payload)))
    try:
        with pytest.raises(ValueError):b.predict_typed("synthetic",{"q":{"type":"noul"}})
    finally:b.close()


@pytest.mark.parametrize("kwargs",[
    {"benchmark_d3":False},{"key":"secret"},{"url":"http://8.8.8.8:11434","benchmark_trusted_lan_http":True},
    {"url":"http://192.168.0.1:11434"},{"url":"https://example.test:11434"},{"model":"kev:9b"}
])
def test_d3_constructor_fail_closed(kwargs):
    args={"url":"http://127.0.0.1:11434","provider":"d3","model":"d3:2b","benchmark_d3":True}
    args.update(kwargs)
    with pytest.raises(ValueError):SystemOneBackend(**args)


def test_no_production_backend_activation():
    with pytest.raises(ValueError,match="unsupported backend"):configured_backend("d3")


def test_d3_plan_uses_conservative_cap_and_no_network(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(sys,"argv",["native_matrix","--no-config","--model","d3=d3:2b-q8_0",
        "--quality-only","--quality-batches","5,10,16","--plan-only","--out",str(tmp_path/"unused")])
    nm.main()
    plan=json.loads(capsys.readouterr().out)
    assert plan["models"]==[{"provider":"d3","model":"d3:2b-q8_0","configured_batch_cap":16}]
    assert plan["quality_batches"]==[5,10,16]
    assert not (tmp_path/"unused").exists()


@pytest.mark.parametrize("extra",[["--endpoint","192.168.0.1"],
    ["--case-workers","2"],["--input","custom.json","--gold","custom-gold.json"],
    ["--quality-batches","20,40"]])
def test_d3_matrix_blocks_unsupported_scope(monkeypatch,tmp_path,extra):
    monkeypatch.setattr(sys,"argv",["native_matrix","--no-config","--model","d3=d3:2b-q8_0",
        "--quality-only","--quality-batches","5,10","--plan-only","--out",str(tmp_path/"unused"),*extra])
    with pytest.raises(SystemExit) as exc:nm.main()
    assert exc.value.code==2
    assert not (tmp_path/"unused").exists()


def test_d3_config_explicit_and_local():
    m=bc.BenchmarkModel(provider="d3",model="d3:4b")
    cfg=bc.BenchmarkConfig(endpoint="127.0.0.1:11434",models=[m],quality_batches=[5,10])
    assert cfg.models[0].provider=="d3"
    with pytest.raises(ValueError):bc.BenchmarkConfig(endpoint="192.168.0.1:11434",models=[m])
    remote=bc.BenchmarkConfig(endpoint="192.168.0.1:11434",trusted_lan_http=True,models=[m],
                              gpu_monitor="ssh",gpu_ssh_target="h100")
    assert remote.gpu_monitor=="ssh"
    with pytest.raises(ValueError):
        bc.BenchmarkConfig(endpoint="192.168.0.1:11434",trusted_lan_http=True,models=[m],gpu_monitor="local")


def test_d3_lan_native_request_and_plan(monkeypatch,tmp_path,capsys):
    def handler(req):
        assert str(req.url)=="http://192.168.0.134:18080/v1/systemone"
        assert "authorization" not in req.headers
        return httpx.Response(200,json={"answers":{"q":{"type":"noul","noul":.8}}})
    b=SystemOneBackend("http://192.168.0.134:18080",provider="d3",model="d3:2b",
                       benchmark_d3=True,benchmark_trusted_lan_http=True,transport=httpx.MockTransport(handler))
    try:assert b.predict("synthetic",{"q":{"type":"noul"}})=={"q":.8}
    finally:b.close()
    monkeypatch.setattr(sys,"argv",["native_matrix","--no-config","--model","d3=d3:2b",
        "--endpoint","192.168.0.134:18080","--trusted-lan-http","--probe-only","--plan-only",
        "--gpu-monitor","ssh","--gpu-ssh-target","h100","--out",str(tmp_path/"unused")])
    nm.main()
    plan=json.loads(capsys.readouterr().out)
    assert plan["endpoint_transport"]=="trusted_lan_http" and plan["gpu_monitor"]["mode"]=="ssh"
    assert not (tmp_path/"unused").exists()
