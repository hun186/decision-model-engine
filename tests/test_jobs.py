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
