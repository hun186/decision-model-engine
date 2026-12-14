import time
from threading import Event,Lock
import pytest
from dme.jobs import Jobs
from dme.core import MatchRequest

class Backend:
    name='test-double'
    max_questions=100
    def predict(self,state,questions): return dict.fromkeys(questions,.9)
def data():
    return MatchRequest.model_validate({'documents':[{'id':str(i),'text':'原文'} for i in range(3)],
        'requirements':[{'id':'r','title':'要項','aspects':[{'id':'a','focus':'內容'}]}]})
def await_terminal(q,key):
    end=time.monotonic()+3
    while time.monotonic()<end:
        s=q.status(key)
        if s['status'] in ('completed','failed','cancelled'):return s
        time.sleep(.01)
    pytest.fail('job did not complete')
def test_job_progress_and_result():
    q=Jobs(Backend(),Lock())
    try:
        key=q.submit(data())['job_id']
        s=await_terminal(q,key)
        assert s['status']=='completed' and s['processed_documents']==3
        assert q.result(key)['pairs']==3 and len(q.result(key)['results'])==3
    finally:q.close()
def test_cancel_queued_and_bound():
    lock=Lock();lock.acquire()
    q=Jobs(Backend(),lock,max_active=1)
    try:
        key=q.submit(data())['job_id']
        with pytest.raises(OverflowError):q.submit(data())
        q.cancel_job(key)
        assert await_terminal(q,key)['status']=='cancelled'
        with pytest.raises(RuntimeError):q.result(key)
    finally:lock.release();q.close()
def test_running_cancel_discards_partial():
    entered=Event();release=Event()
    class Slow(Backend):
        def predict(self,state,questions):
            entered.set()
            if not release.wait(2): raise RuntimeError('fixture timeout')
            return super().predict(state,questions)
    q=Jobs(Slow(),Lock())
    try:
        key=q.submit(data())['job_id'];assert entered.wait(2)
        q.cancel_job(key);release.set()
        assert await_terminal(q,key)['status']=='cancelled'
        with pytest.raises(RuntimeError):q.result(key)
    finally:release.set();q.close()
def test_failure_no_partial():
    class Broken(Backend):
        def predict(self,state,questions): raise RuntimeError('private text')
    q=Jobs(Broken(),Lock())
    try:
        key=q.submit(data())['job_id']
        assert await_terminal(q,key)['status']=='failed'
        with pytest.raises(RuntimeError):q.result(key)
    finally:q.close()

def test_job_api_auth(monkeypatch):
    from fastapi.testclient import TestClient
    from dme.api import app
    monkeypatch.setenv('DME_API_KEY','test-secret')
    monkeypatch.setenv('DME_BACKEND','kev')
    auth={'Authorization':'Bearer test-secret'}
    with TestClient(app) as c:
        app.state.jobs.backend=Backend()
        assert c.post('/v1/jobs',json=data().model_dump()).status_code==401
        response=c.post('/v1/jobs',json=data().model_dump(),headers=auth)
        assert response.status_code==202
        key=response.json()['job_id']
        assert c.get('/v1/jobs/'+key).status_code==401
        assert await_terminal(app.state.jobs,key)['status']=='completed'
        assert c.get('/v1/jobs/'+key+'/result',headers=auth).json()['pairs']==3
        assert c.get('/v1/jobs/unknown',headers=auth).status_code==404


def test_job_timing_observations_and_terminal_freeze():
    lock=Lock()
    lock.acquire()
    entered=Event()
    release=Event()
    class Slow(Backend):
        def predict(self,state,questions):
            entered.set()
            if not release.wait(2): raise RuntimeError('fixture timeout')
            return super().predict(state,questions)
    q=Jobs(Slow(),lock)
    try:
        key=q.submit(data())['job_id']
        queued=q.status(key)
        assert queued['status']=='queued'
        assert queued['execution_seconds'] is None
        assert queued['queue_seconds']==queued['age_seconds']>=0
        time.sleep(.02)
        assert q.status(key)['queue_seconds']>=queued['queue_seconds']
        lock.release()
        assert entered.wait(2)
        running=q.status(key)
        assert running['status']=='running'
        assert running['execution_seconds']>=0
        assert running['queue_seconds']>=queued['queue_seconds']
        assert running['age_seconds']>=running['queue_seconds']
        release.set()
        done=await_terminal(q,key)
        assert done['status']=='completed'
        assert done['queue_seconds']==running['queue_seconds']
        assert done['execution_seconds']>=running['execution_seconds']
        assert abs(done['age_seconds']-done['queue_seconds']-done['execution_seconds'])<=.002
        time.sleep(.02)
        assert q.status(key)==done
        assert q.list_jobs()[0]==done
    finally:
        release.set()
        if lock.locked() and not entered.is_set():
            lock.release()
        q.close()


def test_cancel_before_model_execution_has_no_execution_time():
    lock=Lock()
    lock.acquire()
    q=Jobs(Backend(),lock)
    try:
        key=q.submit(data())['job_id']
        q.cancel_job(key)
        done=await_terminal(q,key)
        assert done['status']=='cancelled'
        assert done['execution_seconds'] is None
        assert done['queue_seconds']==done['age_seconds']
        assert q.status(key)==done
    finally:
        lock.release()
        q.close()


def test_window_pair_workload_tracks_complete_groups_not_document_percentage():
    from dme.core import document_windows
    entered=Event()
    release=Event()
    class Mixed(Backend):
        def predict(self,state,questions):
            if state.startswith('長'):
                entered.set()
                if not release.wait(4): raise RuntimeError('fixture timeout')
            return super().predict(state,questions)
    req=MatchRequest.model_validate({
        'documents':[{'id':'short','text':'短文'},{'id':'long','text':'長'*25000}],
        'requirements':[{'id':'r','text':'要項'},{'id':'r2','text':'第二要項'}],
        'document_mode':'auto','chunk_chars':4000,'chunk_overlap':400})
    expected=sum(len(document_windows(d,req.document_mode,req.chunk_chars,req.chunk_overlap)[0])
                 for d in req.documents)*2
    lock=Lock()
    lock.acquire()
    held=True
    q=Jobs(Mixed(),lock)
    try:
        initial=q.submit(req)
        key=initial['job_id']
        assert initial['total_window_pairs']==expected>4
        assert initial['completed_window_pairs']==0
        assert initial['window_pairs_per_second'] is None
        assert initial['estimated_remaining_seconds'] is None
        lock.release()
        held=False
        assert entered.wait(2)
        time.sleep(1.05)
        running=q.status(key)
        assert running['progress_percent']==50
        assert running['completed_window_pairs']==2
        assert running['window_pair_progress_percent']==round(200/expected,2)
        assert running['window_pairs_per_second']>0
        assert running['estimated_remaining_seconds']>0
        release.set()
        done=await_terminal(q,key)
        assert done['status']=='completed'
        assert done['completed_window_pairs']==done['total_window_pairs']==expected
        assert done['window_pair_progress_percent']==100
        assert done['estimated_remaining_seconds']==0
        assert q.result(key)['evaluated_window_pairs']==expected
        assert done['window_pairs_per_second']>0
        assert q.status(key)==done
    finally:
        release.set()
        if held:
            lock.release()
        q.close()


def test_cancelled_inflight_group_does_not_credit_baseline_work():
    entered=Event()
    release=Event()
    class Slow(Backend):
        def predict(self,state,questions):
            entered.set()
            if not release.wait(2): raise RuntimeError('fixture timeout')
            return super().predict(state,questions)
    q=Jobs(Slow(),Lock())
    try:
        key=q.submit(data())['job_id']
        assert entered.wait(2)
        q.cancel_job(key)
        release.set()
        done=await_terminal(q,key)
        assert done['status']=='cancelled'
        assert done['completed_window_pairs']==0
        assert done['total_window_pairs']==3
        assert done['window_pair_progress_percent']==0
        assert done['window_pairs_per_second'] is None
    finally:
        release.set()
        q.close()


def test_provisional_remaining_estimate_snapshot(monkeypatch):
    from dme import jobs as module
    from dme.jobs import Job
    q=Jobs(Backend(),Lock())
    clock=[10.0]
    monkeypatch.setattr(module,'monotonic',lambda: clock[0])
    j=Job('estimate',4,submitted_at=0.0,total_window_pairs=20)
    try:
        assert q._snapshot(j)['estimated_remaining_seconds'] is None
        j.status='running'; j.started_at=10.0
        j.completed_window_pairs=5
        clock[0]=10.9
        assert q._snapshot(j)['estimated_remaining_seconds'] is None
        clock[0]=12.0
        assert q._snapshot(j)['estimated_remaining_seconds']==6.0
        # A long in-flight group increases the estimate; no promised countdown.
        clock[0]=14.0
        assert q._snapshot(j)['estimated_remaining_seconds']==12.0
        j.completed_window_pairs=10
        assert q._snapshot(j)['estimated_remaining_seconds']==4.0
        j.cancel.set()
        assert q._snapshot(j)['estimated_remaining_seconds'] is None
        j.cancel.clear()
        j.completed_window_pairs=20
        # Result formatting can still be in flight after all baseline pairs.
        assert q._snapshot(j)['estimated_remaining_seconds'] is None
        for terminal in ('failed','cancelled','completed'):
            j.status=terminal; j.finished=14.0
            expected=0.0 if terminal=='completed' else None
            assert q._snapshot(j)['estimated_remaining_seconds']==expected
        clock[0]=50.0
        assert q._snapshot(j)['estimated_remaining_seconds']==0.0
    finally:
        q.close()
