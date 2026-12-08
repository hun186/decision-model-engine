from copy import deepcopy

import pytest
from dme.context_calibration import calibrate


def metadata():
    return {"status":"observed","same_reported_digest":True,"endpoints":[{
        "endpoint":"endpoint-1","status":"observed","model":"kev:9b-bf16",
        "digest":"a"*64,"quantization":"BF16","loaded":True,
        "loaded_context_length":8192,"architecture_context_length":32768,
        "declared_num_ctx":8192,"configured_question_limit":100}]}


def usage():
    def row(n,size,tokens,ratio):
        return {"attempted_calls":n,"validated_calls":n,"usage_reported_calls":n,
                "usage_unknown_calls":0,"failed_calls":0,
                "max_reported_payload_bytes":size,"reported_payload_bytes":size*n,
                "max_reported_input_tokens":tokens,"input_tokens_reported":tokens*n,
                "output_tokens_reported":0,"max_observed_input_tokens_per_payload_byte":ratio}
    return {"requests":20,"model_usage":{
        "scope":"request_local_systemone_http_attempts",
        "source":"provider_reported_usage_on_validated_responses",
        "by_kind":{"baseline":row(10,12000,3000,.25),
                   "typed":row(10,10000,5000,.5)}}}


def run(a=None,b=None,result=None,**kwargs):
    options={"model":"kev:9b-bf16","operator_associated":True,**kwargs}
    return calibrate(metadata() if a is None else a,metadata() if b is None else b,
                     usage() if result is None else result,**options)


def test_advisory_is_bounded_by_observed_range_and_margin():
    r=run()
    assert r["status"]=="advisory"
    assert r["observed_context_ceiling"]==8192
    assert r["target_input_output_budget"]==5632
    assert r["recommended_payload_bytes"]==9011
    assert r["by_kind"]["baseline"]["recommended_payload_bytes"]==12000
    assert r["recommended_question_cap"]==20
    assert r["automatic_activation"] is False
    assert run(margin_percent=150)["recommended_payload_bytes"]==7509


def test_operator_association_and_exact_identity_required():
    assert run(operator_associated=False)["reason"]=="operator_run_association_required"
    assert run(model="kev:9b-q8_0")["reason"]=="model_identity_mismatch"
    b=metadata()
    b["endpoints"][0]["digest"]="b"*64
    assert run(b=b)["reason"]=="metadata_unknown_or_changed"
    b=metadata()
    b["endpoints"][0]["loaded_context_length"]=4096
    assert run(b=b)["reason"]=="metadata_unknown_or_changed"
    b=metadata()
    b["endpoints"][0]["loaded"]=False
    assert run(b=b)["reason"]=="metadata_unknown_or_changed"


def test_different_endpoint_limits_and_question_cap():
    a=metadata()
    a["endpoints"].append(deepcopy(a["endpoints"][0]))
    a["endpoints"][1].update(endpoint="endpoint-2",configured_question_limit=8)
    r=run(a=a,b=deepcopy(a))
    assert r["recommended_question_cap"]==8


@pytest.mark.parametrize("key,value,reason",[
    ("usage_unknown_calls",1,"incomplete_or_failed_usage"),
    ("failed_calls",1,"incomplete_or_failed_usage"),
    ("usage_reported_calls",9,"incomplete_or_failed_usage"),
    ("max_observed_input_tokens_per_payload_byte",.1,"invalid_usage"),
    ("max_observed_input_tokens_per_payload_byte",float("inf"),"invalid_usage"),
    ("max_reported_input_tokens",True,"invalid_usage"),
    ("output_tokens_reported",1000,"observed_usage_exceeds_target"),
])
def test_invalid_or_incomplete_samples_block(key,value,reason):
    r=usage()
    r["model_usage"]["by_kind"]["typed"][key]=value
    assert run(result=r)["reason"]==reason


def test_sample_floor_and_call_coverage():
    assert run(min_samples=11)["reason"]=="insufficient_samples"
    r=usage()
    r["requests"]=21
    assert run(result=r)["reason"]=="usage_call_coverage_mismatch"
    assert run(result={})["reason"]=="usage_missing"


def test_never_extrapolates_above_observed_maximum():
    r=usage()
    row=r["model_usage"]["by_kind"]["typed"]
    row.update(max_reported_input_tokens=1000,input_tokens_reported=10000,
               max_observed_input_tokens_per_payload_byte=.1)
    assert run(result=r)["recommended_payload_bytes"]==10000
