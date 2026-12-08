import os
import hmac
from contextlib import asynccontextmanager
from threading import Lock
from fastapi import FastAPI, HTTPException, Header
from .core import configured_backend, MatchRequest, match

@asynccontextmanager
async def lifespan(app):
    app.state.key=os.getenv('DME_API_KEY','')
    if not app.state.key: raise RuntimeError('DME_API_KEY is required')
    app.state.backend=configured_backend()
    app.state.lock=Lock()
    try: yield
    finally: app.state.backend.close()

app=FastAPI(title='Decision Model Engine PoC',version='0.1.0',lifespan=lifespan)
@app.get('/health')
def health(): return {'status':'process_alive','model_readiness':'not_checked'}
@app.post('/v1/matches')
def matches(req: MatchRequest, authorization: str=Header(default='')):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')
    if req.question_batch>app.state.backend.max_questions:
        raise HTTPException(422,'Question batch exceeds backend limit')
    if not app.state.lock.acquire(blocking=False): raise HTTPException(429,'Worker busy; retry later')
    try:
        return match(req,app.state.backend)
    except Exception:
        raise HTTPException(502,'Decision backend failed; no partial results accepted') from None
    finally: app.state.lock.release()

from .web import router as demo_router
app.include_router(demo_router)

from pydantic import BaseModel, Field
from .requirement_text import parse_requirement_text

class CompileRequest(BaseModel):
    text: str = Field(min_length=1,max_length=100000)

@app.post('/v1/requirements/compile')
def compile_requirement_text(req: CompileRequest, authorization: str=Header(default='')):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')
    try: return parse_requirement_text(req.text)
    except ValueError:
        raise HTTPException(422,'Invalid or ambiguous requirement sections; review input') from None
