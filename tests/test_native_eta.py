from dme import native_eta as eta

A=("kev-systemone","kev:test","Stress40",10)
B=("kev-systemone","kev:test","Stress40",20)
C=("clef-systemone","clef:test","Stress40",10)
D=("kev-systemone","kev:test","Stress100",10)


def test_dual_slots_and_sequential_model_groups():
    out=eta.forecast([A,B,C],2,{A:[100,120],B:[80],C:[60]},set(),{},0)
    assert out["estimated_remaining_seconds"]==170
    assert out["exact_history_lanes"]==3


def test_active_elapsed_reduces_eta_without_counting_reused_work():
    out=eta.forecast([A,B,C],2,{A:[100],B:[80],C:[60]},{C},{A:20},50)
    assert out["estimated_remaining_seconds"]==80
    assert out["remaining_lanes"]==2


def test_cold_start_and_other_dataset_do_not_invent_eta():
    out=eta.forecast([A,B,D],2,{A:[100]},set(),{},0)
    assert out["estimated_remaining_seconds"] is None
    assert out["unknown_lanes"]==1 and out["same_model_dataset_fallback_lanes"]==1


def test_same_model_dataset_other_batch_is_labelled_fallback():
    out=eta.forecast([A,B],2,{A:[100]},{A},{},0)
    assert out["estimated_remaining_seconds"]==100
    assert out["same_model_dataset_fallback_lanes"]==1


def test_overdue_active_lane_never_predicts_zero():
    out=eta.forecast([A],2,{A:[100]},set(),{A:0},101)
    assert out["estimated_remaining_seconds"] is None and out["overdue_lanes"]==1


def test_finished_and_bad_samples():
    assert eta.forecast([A],2,{}, {A},{},0)["estimated_remaining_seconds"]==0
    assert eta.forecast([A],2,{A:[True,float("nan"),-1]},set(),{},0)["unknown_lanes"]==1



def _history_fixture(root,monkeypatch,*,batch=10,digest="a"*64,fixture="fixture40",workers=2,
                     reused=False):
    import json
    from dme import native_resume as nr
    root.mkdir()
    def write(path,value):
        raw=json.dumps(value,sort_keys=True).encode()
        path.write_bytes(raw)
        return nr.sha256(raw)
    dataset={"dataset":"Stress40","probe_question_count":100,"probe_sha256":"probe"}
    for kind in ("input","gold"):
        dataset[kind+"_sha256"]=write(root/f"Stress40-{kind}.json",{"fixture":fixture,"kind":kind})
    plan={"models":[{"provider":"kev","model":"kev:test","configured_batch_cap":100}],
          "datasets":[dataset],"probe_batches":[],"quality_batches":[batch],
          "quality_repeat":1,"quality_modes":["shadow_audit","shadow_shared"],"quality_mode":"shadow_audit",
          "case_workers":workers,"quality_reference_scope":"same_dataset_and_batch_lane",
          "endpoint_transport":"trusted_lan_http","gpu_monitor":{"mode":"none"},
          "planned_cases":2,**{k:dataset[k] for k in eta._SINGLETON_FIELDS}}
    # Use the real signature function, with a small evaluator fixture. Only the
    # source report plan and current runtime determine the expected signature.
    evaluator=root/"evaluator.py"
    evaluator.write_text("# evaluator")
    endpoint="http://192.0.2.1:18080"
    plan["resume_signature"]=nr.signature(plan,endpoint,evaluator)
    meta={"model":"kev:test","digest":digest}
    cases=[]
    for mode in plan["quality_modes"]:
        row={"backend":"kev-systemone","requested_model":"kev:test","dataset":"Stress40",
             "batch":batch,"suite":"stress","quality_mode":mode,"repeat":1,"status":"completed",
             "model_metadata":meta,"metadata_before":meta,"metadata_after":meta,"metrics":{}}
        if reused:
            row["resume_reused"]=True
        name=f"case-{len(cases)+1:04d}.json"
        cases.append({**nr.summary_fields(row),"detail_file":name,"detail_sha256":write(root/name,row)})
    write(root/"matrix.json",{**plan,"run_status":"completed","cases":cases,
          "lane_timings":[{"lane":["kev-systemone","kev:test","Stress40",batch],"wall_seconds":123}]})
    return plan,endpoint,evaluator


def test_cross_plan_history_uses_overlapping_fixture_and_model(tmp_path,monkeypatch):
    plan,endpoint,evaluator=_history_fixture(tmp_path/"source",monkeypatch)
    target={**plan,"quality_batches":[20,40],"planned_cases":4}
    target["models"]=[*plan["models"],{"provider":"clef","model":"other","configured_batch_cap":64}]
    target["datasets"]=[*plan["datasets"],{"dataset":"Stress100"}]
    for key in eta._SINGLETON_FIELDS:
        target.pop(key)
    samples,count,identities=eta.load_history([tmp_path/"source",tmp_path/"source"],target,endpoint,evaluator)
    assert samples=={A:[123]} and count==1
    assert len(identities)==1


def test_cross_plan_history_does_not_reuse_changed_fixture(tmp_path,monkeypatch):
    plan,endpoint,evaluator=_history_fixture(tmp_path/"source",monkeypatch)
    target={**plan,"datasets":[{**plan["datasets"][0],"input_sha256":"changed"}]}
    assert eta.load_history([tmp_path/"source"],target,endpoint,evaluator)==({},0,{})


def test_cross_plan_history_rejects_policy_endpoint_and_reused_timing(tmp_path,monkeypatch):
    import pytest
    plan,endpoint,evaluator=_history_fixture(tmp_path/"source",monkeypatch)
    with pytest.raises(ValueError):
        eta.load_history([tmp_path/"source"],{**plan,"quality_repeat":2},endpoint,evaluator)
    with pytest.raises(ValueError):
        eta.load_history([tmp_path/"source"],plan,"http://192.0.2.2:18080",evaluator)
    prior,endpoint,evaluator=_history_fixture(tmp_path/"reused",monkeypatch,reused=True)
    with pytest.raises(ValueError):
        eta.load_history([tmp_path/"reused"],prior,endpoint,evaluator)


def test_cross_plan_history_rejects_conflicting_model_identity(tmp_path,monkeypatch):
    import pytest
    plan,endpoint,evaluator=_history_fixture(tmp_path/"source",monkeypatch)
    _history_fixture(tmp_path/"other",monkeypatch,digest="b"*64)
    with pytest.raises(ValueError,match="conflicting historical"):
        eta.load_history([tmp_path/"source",tmp_path/"other"],plan,endpoint,evaluator)


def test_discard_model_history_is_scoped():
    samples={A:[10,20],B:[30],C:[40]}
    assert eta.discard_model_history(samples,A[:2])==3
    assert samples=={C:[40]}
