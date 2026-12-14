"""Bounded process-local job queue for the demonstration service."""
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass,field
from threading import Event,Lock
from time import monotonic
from uuid import uuid4
from .core import match, document_windows
from .model_usage import merge_usage
from .service_budget import ServicePolicy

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
    result_format: str='match'
    result_formatter: Callable[[dict],dict]|None=None
    seq: int=0
    submitted_at: float=field(default_factory=monotonic)
    started_at: float|None=None
    total_window_pairs: int=0
    completed_window_pairs: int=0

class Jobs:
    def __init__(self,backend,backend_lock,max_active=3,max_finished=5,ttl=1800,*,policy=None):
        self.backend=backend;self.backend_lock=backend_lock
        self.policy=policy or ServicePolicy()
        self.max_active=max_active;self.max_finished=max_finished;self.ttl=ttl
        self.lock=Lock();self.jobs={};self.closed=False;self._seq=0
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='dme-job')

    def _prune(self):
        now=monotonic()
        done=sorted((j for j in self.jobs.values() if j.status in TERMINAL),key=lambda j:j.finished)
        for j in done:
            if now-j.finished>=self.ttl: self.jobs.pop(j.id,None)
        remaining=[j for j in done if j.id in self.jobs]
        for j in remaining[:max(0,len(remaining)-self.max_finished)]:
            self.jobs.pop(j.id,None)

    def submit(self,req,*,result_format='match',result_formatter=None):
        with self.lock:
            self._prune()
            if self.closed or sum(j.status not in TERMINAL for j in self.jobs.values())>=self.max_active:
                raise OverflowError('queue full or unavailable')
            req=self.policy.prepare(req,self.backend)
            aspects=sum(len(r.aspects) for r in req.requirements)
            total_pairs=sum(len(document_windows(d,req.document_mode,req.chunk_chars,req.chunk_overlap)[0])
                            for d in req.documents)*aspects
            self._seq+=1
            j=Job(uuid4().hex,len(req.documents),result_format=result_format,result_formatter=result_formatter,seq=self._seq,total_window_pairs=total_pairs)
            self.jobs[j.id]=j
            try: self.pool.submit(self._work,j,req)
            except Exception:
                self.jobs.pop(j.id,None);raise
            return self._snapshot(j)

    def _snapshot(self,j):
        now=j.finished if j.finished is not None else monotonic()
        queue_end=j.started_at if j.started_at is not None else now
        queue_seconds=round(max(0.0,queue_end-j.submitted_at),3)
        execution_seconds=round(max(0.0,now-j.started_at),3) if j.started_at is not None else None
        elapsed=now-j.started_at if j.started_at is not None else None
        rate=(round(j.completed_window_pairs/elapsed,3)
              if elapsed is not None and elapsed>=1 and j.completed_window_pairs else None)
        # A provisional current-job estimate, not a calibrated model or queue ETA.
        # Use unrounded observations and only credit fully accepted groups.
        remaining=j.total_window_pairs-j.completed_window_pairs
        estimate=None
        if j.status=='completed':
            estimate=0.0
        elif (j.status=='running' and not j.cancel.is_set() and
              elapsed is not None and elapsed>=1 and
              j.completed_window_pairs>0 and remaining>0):
            estimate=round(elapsed*remaining/j.completed_window_pairs,1)
        work_pct=round(j.completed_window_pairs*100.0/j.total_window_pairs,2) if j.total_window_pairs else 0.0
        pct=round(j.processed_documents*100.0/j.total_documents,2) if j.total_documents else 0.0
        return {'job_id':j.id,'status':j.status,'processed_documents':j.processed_documents,
                'total_documents':j.total_documents,'progress_percent':pct,
                'result_available':j.status=='completed','result_format':j.result_format,
                'cancellation_requested':j.cancel.is_set(),
                'queue_seconds':queue_seconds,'execution_seconds':execution_seconds,
                'age_seconds':round(max(0.0,now-j.submitted_at),3),
                'total_window_pairs':j.total_window_pairs,'completed_window_pairs':j.completed_window_pairs,
                'window_pair_progress_percent':work_pct,'window_pairs_per_second':rate,
                'estimated_remaining_seconds':estimate}

    def list_jobs(self,*,expected_format=None):
        with self.lock:
            self._prune()
            items=[j for j in self.jobs.values() if expected_format is None or j.result_format==expected_format]
            items.sort(key=lambda j:j.seq,reverse=True)
            return [self._snapshot(j) for j in items]

    def _get(self,key,expected_format=None):
        j=self.jobs[key]
        if expected_format is not None and j.result_format!=expected_format:
            raise KeyError(key)
        return j

    def status(self,key,*,expected_format=None):
        with self.lock:
            self._prune()
            return self._snapshot(self._get(key,expected_format))

    def result(self,key,*,expected_format=None):
        with self.lock:
            self._prune()
            j=self._get(key,expected_format)
            if j.status!='completed': raise RuntimeError('result unavailable')
            return j.result

    def cancel_job(self,key,*,expected_format=None):
        with self.lock:
            self._prune()
            j=self._get(key,expected_format)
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
            with self.lock:
                j.started_at=monotonic();j.status='running'
            start=j.started_at;combined=None
            width=self.policy.effective_width
            for i in range(0,len(req.documents),width):
                if j.cancel.is_set(): break
                group=req.documents[i:i+width]
                single=req.model_copy(update={'documents':group})
                part=match(single,self.backend,document_concurrency=width)
                if j.cancel.is_set(): break
                if combined is None: combined=part
                else:
                    combined['results'].extend(part['results'])
                    for key in ('requests','pairs','evaluated_window_pairs','evidence_requests_attempted','evidence_questions_attempted','evidence_failed_pairs','evidence_negative_pairs_audited','evidence_negative_pairs_with_candidates','evidence_incomplete_pairs','recovery_requests_attempted','recovery_questions_attempted','recovery_attempted_pairs','recovery_candidate_pairs','recovery_failed_pairs'):
                        if key in part: combined[key]+=part[key]
                    if 'model_usage' in part:
                        merge_usage(combined['model_usage'],part['model_usage'])
                    if 'document_service_seconds' in part:
                        combined['document_service_seconds'].extend(part['document_service_seconds'])
                with self.lock:
                    j.processed_documents+=len(group)
                    j.completed_window_pairs+=part['evaluated_window_pairs']
            if j.cancel.is_set(): self._finish(j,'cancelled')
            elif combined is not None and j.processed_documents==j.total_documents:
                combined['elapsed_seconds']=monotonic()-start
                final_result=j.result_formatter(combined) if j.result_formatter is not None else combined
                self._finish(j,'completed',final_result)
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
