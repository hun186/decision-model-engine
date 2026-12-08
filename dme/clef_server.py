"""Text-only local Clef wrapper. Run only with a reviewed local model snapshot."""
import hmac
import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, ConfigDict

class Question(BaseModel):
    model_config=ConfigDict(extra='forbid')
    type: str
    instructions: str=Field(min_length=1,max_length=13000)

class Request(BaseModel):
    model_config=ConfigDict(extra='forbid')
    model: str
    state: str=Field(min_length=1,max_length=24000)
    questions: dict[str,Question]=Field(min_length=1,max_length=64)

def checked_length(encode,tokenizer,processor,request,limit=16384):
    # The upstream text-only encoder tokenizes state separately and may slice it.
    # Measure fixed schema overhead with an empty state, then add full state.
    empty=encode(tokenizer,{**request,'state':''},max_length=limit,processor=processor)
    state_tokens=len(tokenizer(request['state'],add_special_tokens=False).input_ids)
    full=len(empty.input_ids)+state_tokens
    if full>limit:
        raise ValueError('full state plus schema exceeds token budget')
    return full

@asynccontextmanager
async def lifespan(app):
    import torch
    path=Path(os.environ['CLEF_MODEL_PATH']).resolve(strict=True)
    revision=os.environ['CLEF_MODEL_REVISION']
    if not re.fullmatch(r'[a-f0-9]{40}',revision) or path.name!=revision:
        raise RuntimeError('reviewed revision-named local snapshot required')
    key=os.environ['CLEF_API_KEY']
    if not key or not (path/'joint_schema_model.py').is_file():
        raise RuntimeError('API key and reviewed local checkpoint required')
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError('CUDA BF16 required for this PoC')
    sys.path.insert(0,str(path))
    from joint_schema_model import load_release_model,encode_record,systemone
    model,processor=load_release_model(path,device='cuda',dtype=torch.bfloat16,local_files_only=True)
    app.state.revision=revision
    app.state.model=model
    app.state.processor=processor
    app.state.encode=encode_record
    app.state.infer=systemone
    app.state.key=key
    app.state.lock=Lock()
    yield

app=FastAPI(title='Local Clef SystemOne PoC',lifespan=lifespan)

@app.get('/health')
def health(): return {'status':'ready','model':'clef-flash','precision':'bf16','revision':app.state.revision}

@app.post('/v1/systemone')
def decide(req: Request, authorization: str=Header(default='')):
    if not hmac.compare_digest(authorization.encode(),('Bearer '+app.state.key).encode()):
        raise HTTPException(401,'Unauthorized')
    if req.model!='clef-flash' or any(q.type!='noul' for q in req.questions.values()):
        raise HTTPException(422,'Only clef-flash text noul supported')
    if not app.state.lock.acquire(blocking=False):
        raise HTTPException(429,'Worker busy')
    try:
        record=req.model_dump()
        try:
            total=checked_length(app.state.encode,app.state.processor.tokenizer,app.state.processor,record)
        except ValueError:
            raise HTTPException(422,'Input exceeds complete-state token budget') from None
        result=app.state.infer(app.state.model,app.state.processor,record,max_length=16384)
        if result.get('usage',{}).get('input_tokens')!=total:
            raise HTTPException(502,'Unexpected token count; refusing possibly truncated result')
        return result
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(502,'Clef inference failed') from None
    finally: app.state.lock.release()
