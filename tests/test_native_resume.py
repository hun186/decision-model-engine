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
