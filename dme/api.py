import os
import hmac
from contextlib import asynccontextmanager
from threading import Lock
from fastapi import FastAPI, HTTPException, Header, Response
from .core import configured_backend, AsyncMatchRequest, MatchRequest, match
from .batch_dispatch import PayloadLimitError
from .jobs import Jobs
from .service_budget import ServicePolicy, BudgetedBackend

@asynccontextmanager
async def lifespan(app):
    app.state.key=os.getenv('DME_API_KEY','')
    if not app.state.key: raise RuntimeError('DME_API_KEY is required')
    backend=configured_backend()
    app.state.policy=getattr(backend,'service_policy',ServicePolicy())
    try:
        app.state.backend=BudgetedBackend(backend,app.state.policy)
        app.state.lock=Lock()
        app.state.jobs=Jobs(app.state.backend,app.state.lock,policy=app.state.policy)
        try: yield
        finally: app.state.jobs.close()
    finally: backend.close()

app=FastAPI(title='Decision Model Engine PoC',version='0.1.0',lifespan=lifespan)
@app.get('/health')
def health(): return {'status':'process_alive','model_readiness':'not_checked'}
@app.get('/v1/runtime')
def runtime(response: Response, authorization: str=Header(default='')):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')
    response.headers['Cache-Control']='no-store'
    policy=app.state.policy
    backend=app.state.backend
    return {'scope':'process_local_client_calls','model_readiness':'not_checked',
            'effective_document_concurrency':policy.effective_width,
            'default_question_batch':policy.question_batch,
            'configured_question_limit':backend.max_questions,
            'task_busy':app.state.lock.locked(),
            'observations':backend.runtime_snapshot()}

@app.post('/v1/matches')
def matches(req: MatchRequest, authorization: str=Header(default='')):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')
    try: req=app.state.policy.prepare(req,app.state.backend)
    except ValueError: raise HTTPException(422,'Question batch exceeds backend limit') from None
    if not app.state.lock.acquire(blocking=False): raise HTTPException(429,'Worker busy; retry later')
    try:
        return match(req,app.state.backend,document_concurrency=app.state.policy.effective_width)
    except PayloadLimitError:
        raise HTTPException(422,'Input exceeds selected payload budget; reduce window size or revise budget') from None
    except Exception:
        raise HTTPException(502,'Decision backend failed; no partial results accepted') from None
    finally: app.state.lock.release()

from .web import router as demo_router
from .simple_api import router as simple_router
from .excel_api import router as excel_router
from .csv_api import router as csv_router
app.include_router(demo_router)
app.include_router(simple_router)
app.include_router(excel_router)
app.include_router(csv_router)

from pydantic import BaseModel, Field
from datetime import date
from typing import Literal
from .core import Requirement, Aspect, RAW_FOCUS
from .requirement_text import parse_requirement_text

class CompileRequest(BaseModel):
    text: str = Field(min_length=1,max_length=100000)
    mode: Literal['explicit_sections','raw_direct'] = 'explicit_sections'
    requirement_id: str = Field(default='RAW-001',min_length=1,max_length=100)
    title: str = Field(default='原始蒐集要項',min_length=1,max_length=300)
    reference_date: date | None = None

@app.post('/v1/requirements/compile')
def compile_requirement_text(req: CompileRequest, authorization: str=Header(default='')):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')
    try:
        if req.mode=='raw_direct':
            r=Requirement(id=req.requirement_id,title=req.title,raw_text=req.text,reference_date=req.reference_date,
                          aspects=[Aspect(id='overall',focus=RAW_FOCUS)])
            return {'requirements':[r.model_dump(mode='json')],'mode':'raw_direct','requires_review':True,
                    'source_spans':[{'requirement_id':r.id,'aspect_id':'overall','section':'raw',
                                     'char_start':0,'char_end':len(req.text)}],
                    'limitations':['overall relevance only; no automatic department routing or semantic decomposition',
                                   'relative dates require a reference date; no deterministic time filtering']}
        return parse_requirement_text(req.text)
    except ValueError:
        raise HTTPException(422,'Invalid or ambiguous requirement sections; review input') from None

def require_job_key(authorization):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')

@app.get('/v1/jobs')
def list_jobs(response: Response, authorization: str=Header(default='')):
    require_job_key(authorization)
    response.headers['Cache-Control']='no-store'
    return {'scope':'process_local_in_memory','jobs':app.state.jobs.list_jobs(expected_format='match')}

@app.post('/v1/jobs',status_code=202)
def submit_job(req: AsyncMatchRequest, authorization: str=Header(default='')):
    require_job_key(authorization)
    try:return app.state.jobs.submit(req,result_format='match')
    except OverflowError:raise HTTPException(429,'Job queue full') from None
    except ValueError:raise HTTPException(422,'Question batch exceeds backend limit') from None

@app.get('/v1/jobs/{job_id}')
def job_status(job_id: str, authorization: str=Header(default='')):
    require_job_key(authorization)
    try:return app.state.jobs.status(job_id,expected_format='match')
    except KeyError:raise HTTPException(404,'Job not found') from None

@app.get('/v1/jobs/{job_id}/result')
def job_result(job_id: str, authorization: str=Header(default='')):
    require_job_key(authorization)
    try:return app.state.jobs.result(job_id,expected_format='match')
    except KeyError:raise HTTPException(404,'Job not found') from None
    except RuntimeError:raise HTTPException(409,'Complete result unavailable') from None

@app.post('/v1/jobs/{job_id}/cancel',status_code=202)
def cancel_job(job_id: str, authorization: str=Header(default='')):
    require_job_key(authorization)
    try:return app.state.jobs.cancel_job(job_id,expected_format='match')
    except KeyError:raise HTTPException(404,'Job not found') from None
