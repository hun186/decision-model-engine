import json
import sys
import httpx
import pytest

from dme.benchmark_connection import benchmark_endpoint, gpu_command
from dme.core import SystemOneBackend
from dme import native_matrix


@pytest.mark.parametrize("url",["http://10.1.2.3:11434","172.16.1.2:11434","192.168.1.20"])
def test_lan_requires_explicit_opt_in(url):
    with pytest.raises(ValueError):
        benchmark_endpoint(url)
    result=benchmark_endpoint(url,trusted_lan_http=True)
    assert result.startswith("http://")
    with pytest.raises(ValueError):
        SystemOneBackend(result)
    with SystemOneBackend(result,benchmark_trusted_lan_http=True).client as client:
        assert client.trust_env is False


@pytest.mark.parametrize("url",["http://8.8.8.8:11434","http://169.254.169.254","http://172.32.1.2",
    "http://100.64.1.2","http://example.com","http://user:pass@192.168.1.1",
    "http://192.168.1.1/path","http://192.168.1.1?x=2","http://192.168.1.1#x",
    "http://192.168.1.1:0","http://192.168.1.1:99999","http://192.168.1.1\\evil"])
def test_lan_exceptions_do_not_accept_public_or_ambiguous_urls(url):
    with pytest.raises(ValueError):
        benchmark_endpoint(url,trusted_lan_http=True)


def test_native_call_only_with_explicit_benchmark_flag():
    def handler(req):
        assert req.url==httpx.URL("http://192.168.1.20:11434/v1/systemone")
        assert "authorization" not in req.headers
        q=json.loads(req.content)["questions"]
        return httpx.Response(200,json={"answers":{k:{"type":"noul","noul":.8} for k in q}})
    with pytest.raises(ValueError):
        SystemOneBackend("http://192.168.1.20:11434",key="secret",benchmark_trusted_lan_http=True)
    b=SystemOneBackend("http://192.168.1.20:11434",transport=httpx.MockTransport(handler),
                      benchmark_trusted_lan_http=True)
    try:
        assert b.predict("fictional",{"q":{"type":"noul","instructions":"check"}})=={"q":.8}
    finally:
        b.close()


def test_https_and_loopback_remain_supported():
    assert benchmark_endpoint("https://server.example:11434")=="https://server.example:11434"
    assert benchmark_endpoint("http://127.0.0.1:11435")=="http://127.0.0.1:11435"


@pytest.mark.parametrize("target",["-oProxyCommand=bad","user@host;bad","host:22","host\ncommand","host -x"])
def test_ssh_target_not_an_option_or_command(target):
    with pytest.raises(ValueError):
        gpu_command("ssh",target)


def test_ssh_is_noninteractive_readonly_fixed_command():
    cmd=gpu_command("ssh","h100-monitor")
    assert cmd[0]=="ssh" and "BatchMode=yes" in cmd and "StrictHostKeyChecking=yes" in cmd
    assert cmd[-4:][0]=="h100-monitor"
    assert cmd[-3]=="nvidia-smi"
    assert gpu_command("none") is None
    with pytest.raises(ValueError):
        gpu_command("none","h100-monitor")


def test_disabled_monitor_never_starts_subprocess(monkeypatch):
    monkeypatch.setattr(native_matrix.subprocess,"run",lambda *a,**k:pytest.fail("unexpected subprocess"))
    with native_matrix.monitor_factory("none")() as mon:
        pass
    assert mon.report()["status"]=="disabled" and mon.report()["gpus"]=={}


def test_ssh_monitor_failure_keeps_headroom_unknown(monkeypatch):
    def fail(*a,**kw):
        raise TimeoutError()
    monkeypatch.setattr(native_matrix.subprocess,"run",fail)
    with native_matrix.monitor_factory("ssh",target="h100",interval=60)() as mon:
        pass
    assert mon.report()["status"]=="unavailable"
    assert mon.report()["monitor_mode"]=="ssh"
    assert mon.report()["sample_errors"]==2


def test_direct_cli_plan_does_not_require_ssh_or_gpu(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(native_matrix.subprocess,"run",lambda *a,**k:pytest.fail("unexpected subprocess"))
    monkeypatch.setattr(sys,"argv",["native_matrix","--endpoint","192.168.1.20","--trusted-lan-http",
        "--model","kev=kev:9b-bf16","--probe-only","--plan-only","--out",str(tmp_path/"plan")])
    native_matrix.main()
    plan=json.loads(capsys.readouterr().out)
    assert plan["endpoint_transport"]=="trusted_lan_http"
    assert plan["gpu_monitor"]["mode"]=="none"
    assert not (tmp_path/"plan").exists()


def test_direct_cli_blocks_local_gpu_and_custom_cleartext(monkeypatch,tmp_path):
    args=["native_matrix","--endpoint","192.168.1.20","--trusted-lan-http",
          "--model","kev=kev:9b-bf16","--probe-only","--plan-only","--out",str(tmp_path/"plan")]
    for extra in (["--gpu-monitor","local"],["--input","private.json","--gold","gold.json"]):
        monkeypatch.setattr(sys,"argv",args+extra)
        with pytest.raises(SystemExit) as exc:
            native_matrix.main()
        assert exc.value.code==2
