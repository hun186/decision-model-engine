import json
from pathlib import Path

import pytest

from dme.core import MatchRequest
from dme.native_matrix import FIXTURE, GpuMonitor, call_stats, fixed_probe, run_model, validate_fixture


class Fake:
    name="kev-systemone"
    model="test"
    max_questions=100
    def __init__(self):
        self.sizes=[]
    def predict(self,state,questions):
        self.sizes.append(len(questions))
        return dict.fromkeys(questions,.9)
    def predict_typed(self,state,questions):
        self.sizes.append(len(questions))
        result={}
        for k,q in questions.items():
            if q["type"]=="noul":
                result[k]={"type":"noul","noul":.9}
            else:
                result[k]={"type":"choice","choice":"none","confidence":1.,
                           "probabilities":{v:float(v=="none") for v in q["criteria"]}}
        return result


def fixture():
    data=json.loads((FIXTURE/"dme-stress-40.json").read_text(encoding="utf-8-sig"))
    gold=json.loads((FIXTURE/"dme-stress-40-gold.json").read_text(encoding="utf-8-sig"))
    return data,gold


class NoGpu:
    def __enter__(self):
        return self
    def __exit__(self,*args):
        pass
    def report(self):
        return {"status":"unavailable","gpus":{}}


def inspect(b):
    return {"digest":"a"*64,"quantization":"BF16","loaded":True}


def test_real_fixture_fixed_probe_and_physical_batch_caps():
    data,gold=fixture()
    state,bank=fixed_probe(validate_fixture(data,gold))
    assert len(bank)==100
    assert len(state)==23
    assert {q["type"] for q in bank.values()}=={"noul","choice"}
    b=Fake()
    rows=[]
    run_model(data,gold,b,batches=[1,20,64,80,100],quality_batches=[100],
              repeat=1,quality_repeat=1,monitor=NoGpu,inspect=inspect,save=rows.append)
    assert len(rows)==6
    for row,batch in zip(rows[:5],[1,20,64,80,100]):
        assert row["status"]=="completed"
        assert row["cost"]["max_actual_batch"]==batch
        assert row["cost"]["validated_questions"]==100
        assert row["cost"]["attempted_calls"]==(100+batch-1)//batch
        assert row["quality_parity"]["decision_agreement"]==1
        assert row["quality_parity"]["max_abs_score_delta"]==0
    stress=rows[-1]
    assert stress["status"]=="completed"
    assert stress["metrics"]["evidence"]["requested"]
    assert stress["cost"]["max_actual_batch"]==40
    assert stress["result"]["pairs"]==40


def test_cap_skips_no_fake_measurement():
    data,gold=fixture()
    b=Fake()
    b.max_questions=64
    rows=[]
    run_model(data,gold,b,batches=[1,64,80,100],quality_batches=[],repeat=1,quality_repeat=1,
              monitor=NoGpu,inspect=inspect,save=rows.append)
    assert [r["status"] for r in rows]==["completed","completed","unsupported_batch","unsupported_batch"]
    assert all("cost" not in r for r in rows[2:])
    assert max(b.sizes)==64


def test_bad_gold_prevents_warmup():
    data,gold=fixture()
    gold["sha256"]="wrong"
    b=Fake()
    with pytest.raises(ValueError,match="input/gold"):
        run_model(data,gold,b,batches=[1],quality_batches=[],repeat=1,quality_repeat=1,monitor=NoGpu,inspect=inspect)
    assert b.sizes==[]


def test_gpu_observation_is_sampled_and_per_device():
    samples=iter([{"GPU-a":{"name":"H100","total_mib":81920,"used_mib":20000,"free_mib":61920,"utilization_percent":10}},
                  {"GPU-a":{"name":"H100","total_mib":81920,"used_mib":30000,"free_mib":51920,"utilization_percent":85}}])
    with GpuMonitor(interval=100,reader=lambda:next(samples)) as m:
        pass
    r=m.report()
    assert r["samples"]==2
    assert r["gpus"]["GPU-a"]["peak_sampled_used_mib"]==30000
    assert r["gpus"]["GPU-a"]["min_sampled_free_mib"]==51920


def test_failed_calls_not_counted_as_validated_work():
    r=call_stats([{"status":"completed","questions":20,"elapsed_seconds":1},
                  {"status":"failed","questions":40,"elapsed_seconds":2}],3)
    assert r["attempted_questions"]==60 and r["validated_questions"]==20
    assert r["validated_questions_per_second"]==pytest.approx(20/3)
    assert r["call_p95_seconds"]==1



def test_cooperative_stop_skips_warmup_and_remaining_quality_cases():
    import threading
    data,gold=fixture()
    stop=threading.Event()
    stop.set()
    b=Fake()
    rows=[]
    run_model(data,gold,b,batches=[],quality_batches=[20],repeat=1,quality_repeat=1,
              quality_modes=["shadow_audit","shadow_shared"],monitor=NoGpu,inspect=inspect,
              save=rows.append,stop_event=stop)
    assert b.sizes==[] and rows==[]
    stop.clear()
    def save(row):
        rows.append(row)
        stop.set()
    run_model(data,gold,b,batches=[],quality_batches=[20],repeat=1,quality_repeat=1,
              quality_modes=["shadow_audit","shadow_shared"],monitor=NoGpu,inspect=inspect,
              save=save,stop_event=stop)
    assert len(rows)==1 and rows[0]["quality_mode"]=="shadow_audit"
    assert rows[0]["status"]=="completed"
