import json
import sys

import pytest

from dme import benchmark_config as bc, native_matrix


def config():
    return {"version":1,"endpoint":"192.168.1.20:11434","trusted_lan_http":True,
            "models":[{"provider":"kev","model":"kev:9b-bf16"},
                      {"provider":"clef","model":"clef-flash:9b-q8_0","enabled":False}],
            "batches":[1,20,64],"repeat":2,"gpu_monitor":"none"}


def plan(monkeypatch,tmp_path,capsys,extra=(),cfg=None):
    monkeypatch.chdir(tmp_path)
    path=bc.DEFAULT_CONFIG
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(cfg or config()),encoding="utf-8")
    monkeypatch.setattr(sys,"argv",["native_matrix","--probe-only","--plan-only","--out","unused",*extra])
    native_matrix.main()
    return json.loads(capsys.readouterr().out)


def test_local_config_automatically_loaded(monkeypatch,tmp_path,capsys):
    p=plan(monkeypatch,tmp_path,capsys)
    assert p["configuration_source"]=="local_file"
    assert p["endpoint_transport"]=="trusted_lan_http"
    assert p["models"]==[{"provider":"kev","model":"kev:9b-bf16","configured_batch_cap":100}]
    assert p["probe_batches"]==[1,20,64] and p["probe_repeat"]==2


def test_cli_overrides_model_and_repeat(monkeypatch,tmp_path,capsys):
    p=plan(monkeypatch,tmp_path,capsys,["--model","clef=clef:27b-q8_0","--repeat","1"])
    assert [m["model"] for m in p["models"]]==["clef:27b-q8_0"]
    assert p["probe_repeat"]==1


def test_discovery_overrides_configured_models(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(native_matrix,"discover",lambda url:[("kev","kev:9b-q8_0")])
    p=plan(monkeypatch,tmp_path,capsys,["--discover"])
    assert [m["model"] for m in p["models"]]==["kev:9b-q8_0"]


def test_different_endpoint_does_not_inherit_cleartext_consent(monkeypatch,tmp_path,capsys):
    with pytest.raises(SystemExit):
        plan(monkeypatch,tmp_path,capsys,["--endpoint","192.168.1.21:11434"])
    p=plan(monkeypatch,tmp_path,capsys,["--endpoint","192.168.1.21:11434","--trusted-lan-http"])
    assert p["endpoint_transport"]=="trusted_lan_http"


def test_changed_endpoint_does_not_inherit_ssh(monkeypatch,tmp_path,capsys):
    c=config()
    c.update(gpu_monitor="ssh",gpu_ssh_target="h100")
    p=plan(monkeypatch,tmp_path,capsys,["--endpoint","http://127.0.0.1:11435"],c)
    assert p["gpu_monitor"]["mode"]=="none"


def test_no_config_uses_cli_only(monkeypatch,tmp_path,capsys):
    p=plan(monkeypatch,tmp_path,capsys,["--no-config","--model","kev=kev:other"])
    assert p["configuration_source"]=="cli_defaults"
    assert p["endpoint_transport"]=="loopback_http"
    assert p["probe_repeat"]==3


def test_bad_config_fails_closed(monkeypatch,tmp_path,capsys):
    c=config()
    c["trusted_lan_http"]=False
    with pytest.raises(SystemExit):
        plan(monkeypatch,tmp_path,capsys,cfg=c)
    c=config()
    c["models"][0]["enabled"]="false"
    with pytest.raises(SystemExit):
        plan(monkeypatch,tmp_path,capsys,cfg=c)


def test_initializer_never_overwrites(monkeypatch,tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys,"argv",["benchmark_config","--endpoint","192.168.1.20",
        "--trusted-lan-http","--model","kev=kev:9b-bf16"])
    bc.main()
    original=bc.DEFAULT_CONFIG.read_bytes()
    assert bc.load_config(bc.DEFAULT_CONFIG).endpoint=="http://192.168.1.20:11434"
    with pytest.raises(SystemExit):
        bc.main()
    assert bc.DEFAULT_CONFIG.read_bytes()==original


def test_persisted_workers_do_not_parallelize_probes(monkeypatch,tmp_path,capsys):
    c=config()
    c["case_workers"]=2
    p=plan(monkeypatch,tmp_path,capsys,cfg=c)
    assert p["case_workers"]==1


def test_persisted_quality_workers_and_explicit_override(monkeypatch,tmp_path,capsys):
    monkeypatch.chdir(tmp_path)
    path=bc.DEFAULT_CONFIG
    path.parent.mkdir(parents=True,exist_ok=True)
    c=config()
    c["case_workers"]=2
    path.write_text(json.dumps(c),encoding="utf-8")
    args=["native_matrix","--quality-only","--plan-only","--out","unused"]
    monkeypatch.setattr(sys,"argv",args)
    native_matrix.main()
    assert json.loads(capsys.readouterr().out)["case_workers"]==2
    monkeypatch.setattr(sys,"argv",args+["--case-workers","1"])
    native_matrix.main()
    assert json.loads(capsys.readouterr().out)["case_workers"]==1
