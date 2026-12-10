import json
import hashlib

import pytest

from dme import native_resume as nr


def write(path,value):
    raw=json.dumps(value).encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def source(tmp_path,partial=False):
    meta={"model":"test","digest":"a"*64,"quantization":"BF16"}
    fixture={}
    for kind in ("input","gold"):
        fixture[kind+"_sha256"]=write(tmp_path/f"Stress40-{kind}.json",{"kind":kind})
    plan={"models":[{"provider":"kev","model":"test"}],"datasets":[{"dataset":"Stress40",**fixture}],
          "quality_batches":[10,20],"quality_modes":["shadow_audit","shadow_shared"],"quality_repeat":1}
    rows=[]
    for batch in (10,20):
        for mode in plan["quality_modes"]:
            if partial and batch==20 and mode=="shadow_shared":
                continue
            row={"backend":"kev-systemone","requested_model":"test","dataset":"Stress40","batch":batch,
                 "suite":"stress","quality_mode":mode,"repeat":1,"status":"completed",
                 "model_metadata":meta,"metadata_before":meta,"metadata_after":meta,"metrics":{}}
            name=f"case-{len(rows)+1:04d}.json"
            rows.append({**nr.summary_fields(row),"detail_file":name,"detail_sha256":write(tmp_path/name,row)})
    report={"run_status":"interrupted","resume_signature":"sig","cases":rows}
    write(tmp_path/"matrix.json",report)
    return plan,report


def test_reuses_only_complete_paired_lanes(tmp_path):
    plan,_=source(tmp_path,partial=True)
    lanes,identities,checksum=nr.load_completed_lanes(tmp_path,plan,"sig")
    assert list(lanes)==[("kev-systemone","test","Stress40",10)]
    assert len(next(iter(lanes.values())))==2 and len(identities)==1 and len(checksum)==64


@pytest.mark.parametrize("fault",["signature","fixture","detail","duplicate","running"])
def test_rejects_incompatible_or_corrupted_source(tmp_path,fault):
    plan,report=source(tmp_path)
    sig="sig"
    if fault=="signature":
        sig="different"
    elif fault=="fixture":
        (tmp_path/"Stress40-input.json").write_text("{}")
    elif fault=="detail":
        (tmp_path/"case-0001.json").write_text("{}")
    elif fault=="duplicate":
        report["cases"].append(report["cases"][0])
        write(tmp_path/"matrix.json",report)
    else:
        report["run_status"]="running"
        write(tmp_path/"matrix.json",report)
    with pytest.raises(ValueError):
        nr.load_completed_lanes(tmp_path,plan,sig)


@pytest.mark.parametrize("abandoned",[False,True])
def test_main_resume_preserves_source_and_only_dispatches_missing_lanes(monkeypatch,tmp_path,abandoned):
    import sys
    import threading
    from dme import native_matrix as nm
    observed=[]
    guard=threading.Lock()
    meta={"model":"test","digest":"a"*64,"quantization":"BF16"}
    class Backend:
        def __init__(self,url,*,provider,model,**kwargs):
            self.model=model
            self.name=provider+"-systemone"
        def close(self):
            pass
    def run(data,gold,backend,*,batches,quality_batches,repeat,quality_repeat,quality_modes,monitor,save,stop_event=None,resume_identity=None):
        batch=quality_batches[0]
        with guard:
            observed.append(batch)
        for mode in quality_modes:
            save({"backend":backend.name,"requested_model":backend.model,"suite":"stress",
                  "quality_mode":mode,"batch":batch,"repeat":1,"status":"completed",
                  "model_metadata":meta,"metadata_before":meta,"metadata_after":meta,
                  "elapsed_seconds":1.0,"cost":{"validated_questions":10},"metrics":{}})
    monkeypatch.setattr(nm,"SystemOneBackend",Backend)
    monkeypatch.setattr(nm,"run_model",run)
    monkeypatch.setattr(nm,"inspect_endpoint",lambda backend:meta)
    source_path=tmp_path/"old"
    out=tmp_path/"new"
    args=["native_matrix","--no-config","--model","kev=test","--quality-only","--datasets","40",
          "--quality-batches","10,20","--compare-shared","--case-workers","2"]
    monkeypatch.setattr(sys,"argv",args+["--out",str(source_path)])
    nm.main()
    matrix=source_path/"matrix.json"
    report=json.loads(matrix.read_bytes())
    # Simulate a graceful stop after a complete batch10 pair and half of batch20.
    report["cases"]=[row for row in report["cases"] if not
                     (row["batch"]==20 and row["quality_mode"]=="shadow_shared")]
    report["run_status"]="running" if abandoned else "interrupted"
    matrix.write_text(json.dumps(report),encoding="utf-8")
    before={p.name:p.read_bytes() for p in source_path.iterdir() if p.is_file()}
    observed.clear()
    continuation=["--recover-from",str(source_path),"--confirm-recovery-stopped"] if abandoned else ["--resume-from",str(source_path)]
    monkeypatch.setattr(sys,"argv",args+continuation+["--out",str(out)])
    nm.main()
    resumed=json.loads((out/"matrix.json").read_bytes())
    assert observed==[20]
    assert len(resumed["cases"])==4 and resumed["resume_reused_lanes"]==1
    assert resumed["run_timing"]["validated_questions"]==20
    assert resumed["run_timing"]["reused_cases"]==2
    assert resumed["dispatch_observations"][0]["claimed_lanes"]==1
    assert resumed["continuation_mode"]==("abandoned_index_recovery" if abandoned else "terminal_resume")
    assert before=={p.name:p.read_bytes() for p in source_path.iterdir() if p.is_file()}


def abandoned_source(tmp_path):
    from dme.native_output_lock import output_lease
    plan,report=source(tmp_path,partial=True)
    with output_lease(tmp_path,create=True):
        report["run_status"]="running"
        report["checkpoint_protocol"]="local_writer_lease_v1"
        write(tmp_path/"matrix.json",report)
    return plan,report


def test_abandoned_index_ignores_orphan_and_requires_recovery(tmp_path):
    plan,_=abandoned_source(tmp_path)
    # A detail file without a committed matrix reference is never eligible.
    (tmp_path/"case-9999.json").write_text("unindexed partial file")
    before={p.name:p.read_bytes() for p in tmp_path.iterdir()}
    with pytest.raises(ValueError):
        nr.load_completed_lanes(tmp_path,plan,"sig")
    lanes,_,_=nr.recover_completed_lanes(tmp_path,plan,"sig")
    assert list(lanes)==[("kev-systemone","test","Stress40",10)]
    assert before=={p.name:p.read_bytes() for p in tmp_path.iterdir()}


@pytest.mark.parametrize("fault",["marker","protocol","detail","terminal"])
def test_recovery_rejects_invalid_sources(tmp_path,fault):
    from dme.native_output_lock import LOCK_NAME
    plan,report=abandoned_source(tmp_path)
    if fault=="marker":
        (tmp_path/LOCK_NAME).write_bytes(b"bad")
    elif fault=="protocol":
        report.pop("checkpoint_protocol")
        write(tmp_path/"matrix.json",report)
    elif fault=="detail":
        (tmp_path/"case-0001.json").write_text("damaged")
    else:
        report["run_status"]="completed"
        write(tmp_path/"matrix.json",report)
    with pytest.raises(ValueError):
        nr.recover_completed_lanes(tmp_path,plan,"sig")


def test_os_lease_blocks_live_process_and_recovers_after_kill(tmp_path):
    import subprocess
    import sys
    plan,_=abandoned_source(tmp_path)
    child=subprocess.Popen([sys.executable,"-c",
        "from dme.native_output_lock import output_lease; import sys; "
        "lease=output_lease(sys.argv[1]); lease.__enter__(); print('locked',flush=True); sys.stdin.read()",
        str(tmp_path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert child.stdout.readline().strip()=="locked"
        with pytest.raises(ValueError,match="lease unavailable"):
            nr.recover_completed_lanes(tmp_path,plan,"sig")
    finally:
        child.kill()
        child.communicate(timeout=10)
    lanes,_,_=nr.recover_completed_lanes(tmp_path,plan,"sig")
    assert len(lanes)==1


def test_recovery_cli_requires_explicit_operator_confirmation(monkeypatch,tmp_path):
    import sys
    from dme import native_matrix as nm
    out=tmp_path/"new"
    monkeypatch.setattr(sys,"argv",["native_matrix","--no-config","--model","kev=test",
        "--quality-only","--case-workers","2","--recover-from",str(tmp_path/"old"),"--out",str(out)])
    with pytest.raises(SystemExit) as exc:
        nm.main()
    assert exc.value.code==2 and not out.exists()
