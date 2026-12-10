import threading

from dme.native_worker_status import WorkerStatus,phase


def test_worker_phase_and_elapsed():
    now=[10.0]
    tracker=WorkerStatus(2,clock=lambda:now[0])
    with tracker.lane(("kev-systemone","kev:test","Stress40",20)) as done:
        phase("native_request",quality_mode="shadow_audit",repeat=1,request_questions=20)
        now[0]=15
        row=tracker.snapshot()[0]
        assert row["phase"]=="native_request"
        assert row["attempted_calls"]==1 and row["returned_calls"]==0
        assert row["phase_elapsed_seconds"]==5 and row["lane_elapsed_seconds"]==5
        phase("native_returned")
        assert tracker.snapshot()[0]["returned_calls"]==1
        done("completed")
    row=tracker.snapshot()[0]
    assert row["phase"]=="idle" and row["last_outcome"]=="completed"
    assert row["lane"] is None and row["request_questions"] is None


def test_two_threads_have_distinct_logical_slots_and_reuse():
    tracker=WorkerStatus(2)
    ready=threading.Barrier(3,timeout=5)
    release=threading.Event()
    def run(batch):
        with tracker.lane(("kev-systemone","kev:test","Stress40",batch)) as done:
            phase("warmup")
            ready.wait()
            release.wait(5)
            done("completed")
    threads=[threading.Thread(target=run,args=(b,)) for b in (10,20)]
    for t in threads:
        t.start()
    try:
        ready.wait()
        rows=tracker.snapshot()
        assert {r["lane"][-1] for r in rows}=={10,20}
        assert {r["worker"] for r in rows}=={1,2}
        assert all(r["phase"]=="warmup" for r in rows)
    finally:
        release.set()
        for t in threads:
            t.join(5)
    assert all(r["phase"]=="idle" for r in tracker.snapshot())
    with tracker.lane(("kev-systemone","kev:test","Stress40",40)):
        assert tracker.snapshot()[0]["attempted_calls"]==0
    assert tracker.snapshot()[0]["last_outcome"]=="aborted"


def test_unbound_phase_is_noop_and_snapshot_detached():
    phase("native_request",request_questions=99)
    tracker=WorkerStatus(1)
    with tracker.lane(("kev-systemone","test","Stress40",10)):
        row=tracker.snapshot()[0]
        row["lane"][-1]=99
        assert tracker.snapshot()[0]["lane"][-1]==10
