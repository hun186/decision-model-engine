import copy

import pytest

from dme.native_matrix_summary import summarize, write_csv


def matrix():
    meta={"model":"kev:test","digest":"a"*64,"quantization":"BF16","architecture":"qwen"}
    cases=[]
    for rep,qps in ((1,10),(2,20),(3,30)):
        cases.append({"backend":"kev-systemone","requested_model":"kev:test","dataset":"Stress40",
            "suite":"probe","quality_mode":None,"batch":1,"repeat":rep,"status":"completed",
            "model_metadata":meta.copy(),"metadata_before":meta.copy(),"metadata_after":meta.copy(),
            "elapsed_seconds":100/qps,"cost":{"validated_questions_per_second":qps,"max_actual_batch":1},
            "quality_parity":{"decision_agreement":1,"max_abs_score_delta":0},
            "gpu":{"status":"observed","sample_errors":0,
                "scope":"inference_host_operator_asserted_all_visible_gpus_not_process_specific",
                "monitor_mode":"ssh","host_association":"operator_asserted_not_verified","gpus":{"GPU-a":{"min_sampled_free_mib":2000+rep},
                "GPU-b":{"min_sampled_free_mib":4000}}}})
    return {"models":[{"provider":"kev","model":"kev:test","configured_batch_cap":100}],
        "datasets":[{"dataset":"Stress40","requirement_count":40,"input_sha256":"b"*64,"gold_sha256":"c"*64}],
        "probe_batches":[1,20],"quality_batches":[],"quality_modes":["shadow_audit"],
        "probe_repeat":3,"quality_repeat":1,"cases":cases}


def test_aggregate_missing_groups_and_median(tmp_path):
    r=summarize(matrix())
    a,b=r["groups"]
    assert r["planned_cases"]==6 and r["recorded_cases"]==3
    assert a["status"]=="completed" and b["status"]=="incomplete"
    assert a["metrics"]["questions_per_second"]=={"observations":3,"expected":3,"median":20,"min":10,"max":30}
    assert a["metrics"]["sampled_min_free_mib"]["min"]==2001
    assert b["metrics"]["questions_per_second"]["median"] is None
    assert a["metrics"]["evidence_f1"]["observations"]==0
    write_csv(tmp_path/"out.csv",r["groups"])
    assert "questions_per_second_median" in (tmp_path/"out.csv").read_text(encoding="utf-8-sig")


def test_failed_repeat_and_gpu_sample_errors_not_valid_measurements():
    m=matrix()
    m["cases"][0]["status"]="failed"
    m["cases"][1]["gpu"]["sample_errors"]=1
    g=summarize(m)["groups"][0]
    assert g["status"]=="incomplete"
    assert g["metrics"]["questions_per_second"]["observations"]==2
    assert g["metrics"]["sampled_min_free_mib"]["observations"]==1


def test_digest_change_and_unverified_identity():
    m=matrix()
    m["cases"][0]["metadata_after"]["digest"]="f"*64
    assert summarize(m)["groups"][0]["status"]=="identity_unverified"
    m=matrix()
    for k in ("model_metadata","metadata_before","metadata_after"):
        m["cases"][1][k]["digest"]="f"*64
    assert summarize(m)["groups"][0]["status"]=="identity_unverified"


def test_duplicate_case_rejected():
    m=matrix()
    m["cases"].append(copy.deepcopy(m["cases"][0]))
    with pytest.raises(ValueError,match="duplicate repeat"):
        summarize(m)


def test_unsupported_not_ranked_as_failure_and_blocked_preflight_visible():
    m=matrix()
    m["models"][0]["configured_batch_cap"]=10
    m["cases"].append({"suite":"model_preflight","backend":"kev-systemone","requested_model":"kev:test",
        "dataset":"Stress40","status":"blocked","error_type":"ValueError"})
    r=summarize(m)
    assert r["groups"][1]["status"]=="unsupported_batch"
    assert r["preflight_blockers"][0]["status"]=="blocked"


def test_legacy_or_disabled_gpu_is_unknown_not_zero():
    m=matrix()
    m["cases"][0]["gpu"].pop("host_association")
    m["cases"][1]["gpu"]["status"]="disabled"
    g=summarize(m)["groups"][0]
    assert g["status"]=="completed"
    assert g["metrics"]["sampled_min_free_mib"]["observations"]==1
