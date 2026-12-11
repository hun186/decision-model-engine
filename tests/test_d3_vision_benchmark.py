import base64
import json

import httpx
import pytest

from dme import d3_vision_benchmark as b
from dme import maritime_fixtures as f


def test_generate_stratified_reproducible_and_multilabel(tmp_path):
    p=f.generate(tmp_path/"a",per_scenario=1,seed=23)
    q=f.generate(tmp_path/"b",per_scenario=1,seed=23)
    m,rows,root,sha=b.load_dataset(p,{"base"})
    assert p.read_bytes()==q.read_bytes()
    assert len(rows)==len(f.SCENARIOS)==20
    assert len({r["sha256"] for r in rows})==20
    assert all(len(r["gold"])==16 for r in rows)
    by={r["scenario"]:r["gold"] for r in rows}
    assert by["rescue_and_distress"]["rescue_craft"]==by["rescue_and_distress"]["person_distress_cue"]==1
    assert by["navigation_marker"]["floating_debris"]==0
    assert by["swimmer"]["person_distress_cue"]==0
    assert by["fog_generic_vessel"]["naval_style"] is None
    assert by["cargo_and_debris"]["cargo_vessel"]==by["cargo_and_debris"]["floating_debris"]==1


def test_request_exactly_one_image_all_questions_no_gold(tmp_path):
    p=f.generate(tmp_path/"a",per_scenario=1)
    m,rows,root,_=b.load_dataset(p,{"base"},1)
    raw=b.read_image(root,rows[0]);calls=[]
    def handler(req):
        calls.append(req)
        payload=json.loads(req.content)
        assert req.url.path=="/v1/systemone"
        assert set(payload)=={"model","state","images","questions"}
        assert len(payload["images"])==1 and base64.b64decode(payload["images"][0])==raw
        assert set(payload["questions"])==set(f.QUESTIONS)
        return httpx.Response(200,json={"answers":{q:{"type":"noul","noul":.6} for q in f.QUESTIONS}})
    with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
        scores,obs=b.ask(client,"d3:2b-q8_0",raw,m)
    assert len(calls)==1 and len(scores)==16 and all(v==.6 for v in scores.values())


@pytest.mark.parametrize("value",[True,-.1,1.1,float("nan"),"0.9",10**400])
def test_invalid_probability_is_missing(value):
    assert b.parse_answers({"answers":{"q":{"type":"noul","noul":value}}},["q"])=={"q":None}


def test_missing_answer_ids_and_missing_recall():
    with pytest.raises(ValueError):b.parse_answers({"answers":{}},["q"])
    rows=[{"gold":1,"score":.9,"prediction":1},{"gold":1,"score":None,"prediction":None},
          {"gold":0,"score":.1,"prediction":0},{"gold":None,"score":.9,"prediction":1}]
    m=b.metrics(rows)
    assert m["recall_all_positives"]==.5 and m["accuracy_all"]==2/3 and m["unscored"]==1


def test_checksum_rejects_modified_file(tmp_path):
    p=f.generate(tmp_path/"a",per_scenario=1)
    m=json.loads(p.read_bytes())
    (p.parent/m["images"][0]["path"]).write_bytes(b"bad")
    with pytest.raises(ValueError,match="checksum"):b.load_dataset(p,{"base"})


@pytest.mark.parametrize("url",["http://example.com:11434","http://192.168.1.1:11434","http://localhost:11434",
    "http://127.0.0.1:11434/foo","http://user@127.0.0.1:11434","https://127.0.0.1:11434"])
def test_loopback_only(url):
    with pytest.raises(ValueError):b.endpoint(url)


def test_complete_model_run_records_raw_and_scores(tmp_path):
    p=f.generate(tmp_path/"data",per_scenario=1)
    m,rows,root,_=b.load_dataset(p,{"base"},2)
    calls=[]
    def handler(req):
        if req.url.path=="/api/tags":
            return httpx.Response(200,json={"models":[{"name":"d3:2b-q8_0","digest":"a"*64}]})
        calls.append(req)
        return httpx.Response(200,json={"answers":{q:{"type":"noul","noul":.1} for q in f.QUESTIONS}})
    with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
        result=b.run_model(client,"d3:2b-q8_0",m,rows,root,tmp_path/"run",1,.5,b.monitor_factory("none"))
    assert len(calls)==2 and result["status"]=="completed"
    assert result["returned_valid_decisions"]==32
    assert len((tmp_path/"run"/"requests.jsonl").read_text().splitlines())==2
    assert (tmp_path/"run"/"decisions.csv").exists()



@pytest.mark.parametrize("bad_response",["truncated","overflow"])
def test_bad_response_is_missing_and_next_image_still_runs(tmp_path,bad_response):
    p=f.generate(tmp_path/"data",per_scenario=1)
    m,rows,root,_=b.load_dataset(p,{"base"},2)
    calls=[]
    def handler(req):
        if req.url.path=="/api/tags":
            return httpx.Response(200,json={"models":[{"name":"d3:2b-q8_0","digest":"a"*64}]})
        calls.append(req)
        answers={q:{"type":"noul","noul":.1} for q in f.QUESTIONS}
        if len(calls)==1:
            if bad_response=="truncated":
                return httpx.Response(200,json={"truncated":True,"answers":answers})
            # JSON exponent overflow is not a parse_constant case.
            raw=json.dumps({"answers":answers}).replace("0.1","1e999",1)
            return httpx.Response(200,content=raw,headers={"content-type":"application/json"})
        return httpx.Response(200,json={"answers":answers})
    with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
        result=b.run_model(client,"d3:2b-q8_0",m,rows,root,tmp_path/"run",1,.5,b.monitor_factory("none"))
    assert len(calls)==2 and result["status"]=="completed_with_errors"
    assert result["attempted_image_requests"]==2
    assert result["complete_image_responses"]==1
    assert result["returned_valid_decisions"]==16
    log=[json.loads(line) for line in (tmp_path/"run"/"requests.jsonl").read_text().splitlines()]
    assert len(log)==2 and log[0]["error"]=="ValueError"
    assert all(v is None for v in log[0]["scores"].values())
    assert log[1]["error"] is None


def test_resume_verified_complete_images_only_and_preserves_source(tmp_path):
    from dme import vision_resume as vr
    from dme.native_output_lock import output_lease
    p=f.generate(tmp_path/"data",per_scenario=1)
    m,rows,root,_=b.load_dataset(p,{"base"},3)
    calls=[]
    def handler(req):
        if req.url.path=="/api/tags":
            return httpx.Response(200,json={"models":[{"name":"d3:2b-q8_0","digest":"a"*64}]})
        calls.append(req)
        if len(calls)==2:return httpx.Response(503)
        return httpx.Response(200,json={"answers":{q:{"type":"noul","noul":.1} for q in f.QUESTIONS}})
    old=tmp_path/"old";old.mkdir()
    model="d3:2b-q8_0"
    with output_lease(old,create=True):
        with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
            result=b.run_model(client,model,m,rows,root,old/"d3_2b-q8_0",1,.5,b.monitor_factory("none"))
        b.write_report(old/"summary.json",{"run_status":"completed_with_errors","resume_protocol":"d3-terminal-v1",
            "resume_signature":"sig","models":[model],"configs":[result]})
        with pytest.raises(ValueError,match="lease unavailable"):
            vr.load(old,"sig",[model],rows,1,m["questions"],b.parse_answers)
    before={p.relative_to(old):p.read_bytes() for p in old.rglob("*") if p.is_file()}
    reused,identities,source_hash=vr.load(old,"sig",[model],rows,1,m["questions"],b.parse_answers)
    assert len(reused[model])==2 and identities[model]=="a"*64
    calls.clear()
    with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
        resumed=b.run_model(client,model,m,rows,root,tmp_path/"new",1,.5,b.monitor_factory("none"),
                            reused=reused[model],source_hash=source_hash,expected_digest=identities[model])
    assert len(calls)==1 and resumed["status"]=="completed"
    assert resumed["represented_image_requests"]==3 and resumed["reused_image_requests"]==2
    assert resumed["attempted_image_requests"]==1 and resumed["fresh_valid_decisions"]==16
    assert resumed["returned_valid_decisions"]==48
    assert before=={p.relative_to(old):p.read_bytes() for p in old.rglob("*") if p.is_file()}
    with pytest.raises(ValueError,match="incompatible"):
        vr.load(old,"other",[model],rows,1,m["questions"],b.parse_answers)
    with (old/"d3_2b-q8_0"/"requests.jsonl").open("ab") as fp:fp.write(b"{}\n")
    with pytest.raises(ValueError,match="checksum"):
        vr.load(old,"sig",[model],rows,1,m["questions"],b.parse_answers)


def test_resume_model_digest_change_rejects_before_requests(tmp_path):
    model="d3:2b-q8_0"
    def handler(req):
        assert req.url.path=="/api/tags"
        return httpx.Response(200,json={"models":[{"name":model,"digest":"b"*64}]})
    with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ValueError,match="digest changed"):
            b.run_model(client,model,{},[],tmp_path,tmp_path/"new",1,.5,b.monitor_factory("none"),
                        expected_digest="a"*64)


def test_resume_requires_confirmation(tmp_path):
    with pytest.raises(SystemExit) as exc:
        b.main(["--resume-from",str(tmp_path/"old"),"--out",str(tmp_path/"new")])
    assert exc.value.code==2 and not (tmp_path/"new").exists()


def core8_fixture(tmp_path):
    p=f.generate(tmp_path/"core8",per_scenario=1)
    m=json.loads(p.read_bytes())
    m["schema"]=b.CORE8_SCHEMA
    m["questions"]={k:f.QUESTIONS["vessel_visible"] for k in b.CORE8_QUESTIONS}
    m["labels_zh"]={k:k for k in b.CORE8_QUESTIONS}
    for r in m["images"]:
        r["gold"]={k:None if k=="multi_target_scene" else 0 for k in b.CORE8_QUESTIONS}
    p.write_text(json.dumps(m),encoding="utf-8")
    return p


def test_core8_exact_request_and_metrics(tmp_path):
    p=core8_fixture(tmp_path)
    m,rows,root,_=b.load_dataset(p,{"base"},2)
    calls=[]
    def handler(req):
        if req.url.path=="/api/tags":
            return httpx.Response(200,json={"models":[{"name":"d3:2b-q8_0","digest":"a"*64}]})
        payload=json.loads(req.content)
        assert len(payload["images"])==1 and set(payload["questions"])==set(b.CORE8_QUESTIONS)
        assert set(payload)=={"model","state","images","questions"}
        calls.append(req)
        return httpx.Response(200,json={"answers":{q:{"type":"noul","noul":.1} for q in b.CORE8_QUESTIONS}})
    with httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)) as client:
        result=b.run_model(client,"d3:2b-q8_0",m,rows,root,tmp_path/"run8",1,.5,b.monitor_factory("none"))
    assert len(calls)==2 and result["status"]=="completed"
    assert result["planned_decisions"]==result["returned_valid_decisions"]==16
    assert set(result["quality"]["per_question"])==set(b.CORE8_QUESTIONS)
    assert result["quality"]["overall"]["labeled"]==14
    assert result["quality"]["overall"]["unscored"]==2
    assert all(set(v["per_question"])==set(b.CORE8_QUESTIONS) for v in result["by_scenario"].values())


@pytest.mark.parametrize("fault",["question","gold","variant","wrong_schema"])
def test_core8_incompatible_manifest_rejected(tmp_path,fault):
    p=core8_fixture(tmp_path)
    m=json.loads(p.read_bytes())
    if fault=="question":m["questions"].pop("small_vessel")
    elif fault=="gold":m["images"][0]["gold"].pop("small_vessel")
    elif fault=="variant":m["images"][0]["variant"]="haze"
    elif fault=="wrong_schema":m["schema"]="d3-maritime-pilot-v1"
    p.write_text(json.dumps(m),encoding="utf-8")
    with pytest.raises(ValueError):b.load_dataset(p,{"all"})


@pytest.mark.parametrize("url",["http://8.8.8.8:11434","http://example.com:11434",
    "http://169.254.169.254:11434","http://user:pw@192.168.0.134:11434","http://192.168.0.134:11434/x"])
def test_lan_opt_in_does_not_expand_to_untrusted_destinations(url):
    with pytest.raises(ValueError):b.endpoint(url,trusted_lan_http=True)


@pytest.mark.parametrize("extra",[[],["--confirm-lan-dataset","--gpu-monitor","local"],
    ["--confirm-lan-dataset","--no-gpu-monitor","--gpu-monitor","ssh"],
    ["--confirm-lan-dataset","--gpu-monitor","ssh"]])
def test_lan_requires_data_consent_and_safe_monitor(tmp_path,extra):
    p=core8_fixture(tmp_path)
    out=tmp_path/"blocked"
    with pytest.raises(SystemExit):
        b.main(["--dataset",str(p),"--url","http://192.168.0.134:11434",
                "--trusted-lan-http","--out",str(out),*extra])
    assert not out.exists()


@pytest.mark.parametrize("port",[11434,18080])
def test_lan_core8_cli_uses_actual_http_payload_and_no_local_gpu(tmp_path,monkeypatch,port):
    p=core8_fixture(tmp_path);out=tmp_path/"run"
    calls=[]
    client_class=httpx.Client
    def handler(req):
        assert req.url.host=="192.168.0.134" and req.url.port==port
        assert "authorization" not in req.headers
        if req.url.path=="/api/tags":
            return httpx.Response(200,json={"models":[{"name":"d3:2b-q8_0","digest":"a"*64}]})
        if req.url.path=="/api/version":
            return httpx.Response(200,json={"version":"test"})
        assert req.url.path=="/v1/systemone"
        payload=json.loads(req.content);calls.append(payload)
        assert len(payload["images"])==1 and set(payload["questions"])==set(b.CORE8_QUESTIONS)
        return httpx.Response(200,json={"answers":{q:{"type":"noul","noul":.1} for q in b.CORE8_QUESTIONS}})
    def client(*args,**kwargs):
        assert kwargs["trust_env"] is False and kwargs["follow_redirects"] is False
        return client_class(*args,**kwargs,transport=httpx.MockTransport(handler))
    monkeypatch.setattr(b.httpx,"Client",client)
    from dme import native_matrix
    monkeypatch.setattr(native_matrix.subprocess,"run",lambda *a,**k:pytest.fail("unexpected local GPU sampling"))
    b.main(["--dataset",str(p),"--url",f"http://192.168.0.134:{port}","--trusted-lan-http",
            "--confirm-lan-dataset","--limit","2","--out",str(out)])
    report=json.loads((out/"summary.json").read_bytes())
    assert report["run_status"]=="completed" and len(calls)==2
    assert report["endpoint_transport"]=="trusted_lan_http" and report["gpu_monitor"]["mode"]=="none"
    assert "192.168.0.134" not in (out/"summary.json").read_text(encoding="utf-8")



def test_generated_lan_resume_requires_fresh_consent_but_preserves_signature(tmp_path,monkeypatch):
    old=tmp_path/"old";new=tmp_path/"new";blocked=tmp_path/"blocked"
    calls=[]
    client_class=httpx.Client
    def handler(req):
        if req.url.path=="/api/tags":
            return httpx.Response(200,json={"models":[{"name":"d3:2b-q8_0","digest":"a"*64}]})
        if req.url.path=="/api/version":
            return httpx.Response(200,json={"version":"test"})
        assert req.url.path=="/v1/systemone"
        calls.append(json.loads(req.content))
        if len(calls)==2:return httpx.Response(503)
        return httpx.Response(200,json={"answers":{q:{"type":"noul","noul":.1} for q in f.QUESTIONS}})
    monkeypatch.setattr(b.httpx,"Client",lambda *args,**kwargs:client_class(
        *args,**kwargs,transport=httpx.MockTransport(handler)))
    args=["--url","http://192.168.0.134:11434","--trusted-lan-http",
          "--procedural-smoke","--limit","2"]
    assert b.main(args+["--out",str(old)])==2
    before=json.loads((old/"summary.json").read_bytes())
    assert before["run_status"]=="completed_with_errors" and not before["lan_dataset_confirmed"]
    resume=args+["--resume-from",str(old),"--confirm-resume-stopped"]
    with pytest.raises(SystemExit):b.main(resume+["--out",str(blocked)])
    assert not blocked.exists() and len(calls)==2
    assert b.main(resume+["--confirm-lan-dataset","--out",str(new)])==0
    after=json.loads((new/"summary.json").read_bytes())
    assert after["lan_dataset_confirmed"] and after["resume_signature"]==before["resume_signature"]
    assert after["configs"][0]["reused_image_requests"]==1
    assert after["configs"][0]["attempted_image_requests"]==1 and len(calls)==3
    assert calls[1]==calls[2]
    assert json.loads((old/"summary.json").read_bytes())==before
