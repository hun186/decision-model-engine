"""Bounded process-local job queue for the demonstration service."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass,field
from threading import Event,Lock
from time import monotonic
from uuid import uuid4
from .core import match

TERMINAL={'completed','failed','cancelled'}

@dataclass
class Job:
    id: str
    total_documents: int
    status: str='queued'
    processed_documents: int=0
    cancel: Event=field(default_factory=Event)
    result: dict|None=None
    finished: float|None=None

class Jobs:
    def __init__(self,backend,backend_lock,max_active=3,max_finished=5,ttl=1800):
        self.backend=backend;self.backend_lock=backend_lock
        self.max_active=max_active;self.max_finished=max_finished;self.ttl=ttl
        self.lock=Lock();self.jobs={};self.closed=False
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='dme-job')

    def _prune(self):
        now=monotonic()
        done=sorted((j for j in self.jobs.values() if j.status in TERMINAL),key=lambda j:j.finished)
        for j in done:
            if now-j.finished>=self.ttl: self.jobs.pop(j.id,None)
        remaining=[j for j in done if j.id in self.jobs]
        for j in remaining[:max(0,len(remaining)-self.max_finished)]:
            self.jobs.pop(j.id,None)

    def submit(self,req):
        with self.lock:
            self._prune()
            if self.closed or sum(j.status not in TERMINAL for j in self.jobs.values())>=self.max_active:
                raise OverflowError('queue full or unavailable')
            if req.question_batch>self.backend.max_questions: raise ValueError('batch exceeds backend limit')
            j=Job(uuid4().hex,len(req.documents));self.jobs[j.id]=j
            try: self.pool.submit(self._work,j,req)
            except Exception:
                self.jobs.pop(j.id,None);raise
            return self._snapshot(j)

    def _snapshot(self,j):
        return {'job_id':j.id,'status':j.status,'processed_documents':j.processed_documents,
                'total_documents':j.total_documents,'result_available':j.status=='completed',
                'cancellation_requested':j.cancel.is_set()}

    def status(self,key):
        with self.lock:
            self._prune()
            return self._snapshot(self.jobs[key])

    def result(self,key):
        with self.lock:
            self._prune()
            j=self.jobs[key]
            if j.status!='completed': raise RuntimeError('result unavailable')
            return j.result

    def cancel_job(self,key):
        with self.lock:
            self._prune()
            j=self.jobs[key]
            if j.status not in TERMINAL: j.cancel.set()
            return self._snapshot(j)

    def _finish(self,j,status,result=None):
        with self.lock:
            if j.cancel.is_set(): status='cancelled';result=None
            j.status=status;j.result=result;j.finished=monotonic()
            self._prune()

    def _work(self,j,req):
        acquired=False
        try:
            while not j.cancel.is_set():
                if self.backend_lock.acquire(timeout=.1):
                    acquired=True;break
            if not acquired or j.cancel.is_set():
                self._finish(j,'cancelled');return
            with self.lock: j.status='running'
            start=monotonic();combined=None
            for doc in req.documents:
                if j.cancel.is_set(): break
                single=req.model_copy(update={'documents':[doc]})
                part=match(single,self.backend)
                if j.cancel.is_set(): break
                if combined is None: combined=part
                else:
                    combined['results'].extend(part['results'])
                    for key in ('requests','pairs','evaluated_window_pairs'):
                        if key in part: combined[key]+=part[key]
                with self.lock: j.processed_documents+=1
            if j.cancel.is_set(): self._finish(j,'cancelled')
            elif combined is not None and j.processed_documents==j.total_documents:
                combined['elapsed_seconds']=monotonic()-start
                self._finish(j,'completed',combined)
            else: self._finish(j,'failed')
        except Exception:
            # Neither exception text nor partial decisions enter the public job record.
            self._finish(j,'failed')
        finally:
            if acquired: self.backend_lock.release()

    def close(self):
        with self.lock:
            self.closed=True
            for j in self.jobs.values():
                if j.status not in TERMINAL: j.cancel.set()
        self.pool.shutdown(wait=True,cancel_futures=False)
