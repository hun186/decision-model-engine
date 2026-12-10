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
    def run(data,gold,backend,*,batches,quality_batches,repeat,quality_repeat,quality_modes,monitor,save,stop_event=None):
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



def test_parallel_interrupt_cancels_pending_before_shutdown(monkeypatch):
    stop=threading.Event()
    futures=[]
    shutdown=[]
    class Future:
        cancelled=False
        def done(self):
            return False
        def result(self):
            raise KeyboardInterrupt
        def cancel(self):
            assert stop.is_set()
            self.cancelled=True
    class Executor:
        def __init__(self,max_workers):
            assert max_workers==2
        def submit(self,*args):
            future=Future()
            futures.append(future)
            return future
        def shutdown(self,*,wait,cancel_futures):
            assert stop.is_set() and all(f.cancelled for f in futures)
            shutdown.append((wait,cancel_futures))
    monkeypatch.setattr(nm,"ThreadPoolExecutor",Executor)
    def interrupt(*args,**kwargs):
        raise KeyboardInterrupt
    monkeypatch.setattr(nm,"wait",interrupt)
    with pytest.raises(KeyboardInterrupt):
        nm.run_parallel_lanes(None,"kev","test",[1,2],[10,20],2,stop)
    assert len(futures)==2
    assert shutdown==[(True,True)]


def test_interrupt_persists_partial_matrix_and_does_not_start_next_model(monkeypatch,tmp_path):
    started=[]
    closed=[]
    class Backend:
        def __init__(self,url,*,provider,model,**kwargs):
            self.model=model
            self.name=provider+"-systemone"
        def close(self):
            closed.append(self.model)
    def run(data,gold,backend,*,batches,quality_batches,repeat,quality_repeat,quality_modes,monitor,save,stop_event):
        started.append(backend.model)
        save({"suite":"stress","requested_model":backend.model,"backend":backend.name,
              "quality_mode":quality_modes[0],"batch":quality_batches[0],"repeat":1,
              "status":"completed","elapsed_seconds":1.0,"cost":{"validated_questions":10}})
    def interrupt(lane,provider,model,datasets,quality,workers,stop_event,**kwargs):
        lane(provider,model,datasets[:1],quality[:1])
        stop_event.set()
        lane(provider,model,datasets[:1],quality[1:])
        raise KeyboardInterrupt
    monkeypatch.setattr(nm,"SystemOneBackend",Backend)
    monkeypatch.setattr(nm,"run_model",run)
    monkeypatch.setattr(nm,"run_parallel_lanes",interrupt)
    out=tmp_path/"out"
    monkeypatch.setattr(sys,"argv",["native_matrix","--no-config","--model","kev=kev:9b-bf16",
        "--model","clef=clef-flash:9b-q8_0","--quality-only","--datasets","40",
        "--quality-batches","10,20","--case-workers","2","--out",str(out)])
    with pytest.raises(KeyboardInterrupt):
        nm.main()
    report=json.loads((out/"matrix.json").read_text(encoding="utf-8"))
    assert report["run_status"]=="interrupted"
    assert report["planned_cases"]==4 and len(report["cases"])==1
    assert report["run_timing"]["validated_questions"]==10
    assert started==closed==["kev:9b-bf16"]
    assert (out/report["cases"][0]["detail_file"]).is_file()



def test_slot_refill_does_not_wait_for_first_lane():
    stop=threading.Event()
    first_started=threading.Event()
    third_started=threading.Event()
    lock=threading.Lock()
    order=[]
    def lane(provider,model,datasets,quality):
        batch=quality[0]
        with lock:
            order.append(batch)
        if batch==10:
            first_started.set()
            assert third_started.wait(5)
        elif batch==20:
            assert first_started.wait(5)
        elif batch==30:
            third_started.set()
    stats=nm.run_parallel_lanes(lane,"kev","test",[1],[10,20,30],2,stop)
    assert sorted(order)==[10,20,30]
    assert stats=={"claimed_lanes":3,"acknowledged_lanes":3,"peak_outstanding_lanes":2}


def test_slot_refill_stops_on_lane_failure():
    stop=threading.Event()
    started=[]
    def lane(provider,model,datasets,quality):
        started.append(quality[0])
        raise nm.PersistenceError("checkpoint failed")
    with pytest.raises(nm.PersistenceError):
        nm.run_parallel_lanes(lane,"kev","test",[1],[10,20,30],1,stop)
    assert started==[10] and stop.is_set()


def test_checkpoint_failure_is_not_reclassified_or_refilled(monkeypatch,tmp_path):
    started=[]
    class Backend:
        def __init__(self,url,*,provider,model,**kwargs):
            self.model=model
            self.name=provider+"-systemone"
        def close(self):
            pass
    def run(data,gold,backend,*,batches,quality_batches,repeat,quality_repeat,quality_modes,monitor,save,stop_event):
        started.append(backend.model)
        save({"suite":"stress","requested_model":backend.model,"backend":backend.name,
              "quality_mode":quality_modes[0],"batch":quality_batches[0],"repeat":1,
              "status":"completed","elapsed_seconds":1.0})
    actual_write=nm.write_report
    def write(path,report):
        if path.name.startswith("case-"):
            raise OSError("simulated full disk")
        actual_write(path,report)
    monkeypatch.setattr(nm,"SystemOneBackend",Backend)
    monkeypatch.setattr(nm,"run_model",run)
    monkeypatch.setattr(nm,"write_report",write)
    out=tmp_path/"out"
    monkeypatch.setattr(sys,"argv",["native_matrix","--no-config","--model","kev=test",
        "--model","clef=test2","--quality-only","--datasets","40",
        "--quality-batches","10,20,30","--case-workers","2","--out",str(out)])
    with pytest.raises(nm.PersistenceError):
        nm.main()
    assert 1<=len(started)<=2 and set(started)=={"test"}
    assert json.loads((out/"matrix.json").read_text(encoding="utf-8"))["cases"]==[]
