import json
import sys
import threading
from collections import Counter

import pytest

from dme import native_matrix as nm


def test_two_workers_same_model_independent_lanes(monkeypatch,tmp_path):
    barrier=threading.Barrier(2,timeout=5)
    lock=threading.Lock()
    active=Counter()
    peak=[]
    closed=[]
    class Backend:
        def __init__(self,url,*,provider,model,**kwargs):
            self.model=model
            self.name=provider+"-systemone"
        def close(self):
            with lock:
                closed.append(self.model)
    def run(data,gold,backend,*,batches,quality_batches,repeat,quality_repeat,quality_modes,monitor,save):
        assert batches==[] and len(quality_batches)==1
        batch=quality_batches[0]
        with lock:
            active[backend.model]+=1
            assert sum(active.values())==active[backend.model]
            peak.append(sum(active.values()))
        try:
            barrier.wait()
            for mode in quality_modes:
                save({"suite":"stress","requested_model":backend.model,"backend":backend.name,
                      "quality_mode":mode,"batch":batch,"repeat":1,"status":"completed",
                      "elapsed_seconds":1.0,"cost":{"validated_questions":10}})
            barrier.wait()
        finally:
            with lock:
                active[backend.model]-=1
    monkeypatch.setattr(nm,"SystemOneBackend",Backend)
    monkeypatch.setattr(nm,"run_model",run)
    out=tmp_path/"out"
    monkeypatch.setattr(sys,"argv",["native_matrix","--endpoint","192.168.1.20:18080",
        "--trusted-lan-http","--model","kev=kev:9b-bf16","--model","clef=clef-flash:9b-q8_0",
        "--quality-only","--datasets","40","--quality-batches","10,20","--compare-shared",
        "--case-workers","2","--out",str(out)])
    nm.main()
    report=json.loads((out/"matrix.json").read_text(encoding="utf-8"))
    assert max(peak)==2 and len(closed)==4
    assert report["case_workers"]==2 and report["planned_cases"]==8
    assert report["quality_reference_scope"]=="same_dataset_and_batch_lane"
    assert len(report["cases"])==8
    assert len({(r["requested_model"],r["batch"],r["quality_mode"]) for r in report["cases"]})==8
    assert len({r["detail_file"] for r in report["cases"]})==8
    assert report["run_timing"]["validated_questions"]==80
    assert all((out/r["detail_file"]).exists() for r in report["cases"])


@pytest.mark.parametrize("args",[["--probe-only"],["--quality-only","--gpu-monitor","local"]])
def test_parallel_mode_requires_quality_and_no_gpu_attribution(monkeypatch,tmp_path,args):
    monkeypatch.setattr(sys,"argv",["native_matrix","--model","kev=kev:9b-bf16","--case-workers","2",
        "--plan-only","--out",str(tmp_path/"out"),*args])
    with pytest.raises(SystemExit) as exc:
        nm.main()
    assert exc.value.code==2
