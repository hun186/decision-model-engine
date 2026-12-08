from __future__ import annotations
import math
import os
import time
from typing import Protocol, Literal
from urllib.parse import urlsplit
import httpx
from pydantic import BaseModel, Field, model_validator

class Aspect(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    focus: str = Field(min_length=1,max_length=3000)
    units: list[str] = Field(default_factory=list,max_length=20)

class Requirement(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    title: str = Field(min_length=1,max_length=300)
    background: str = Field(default='',max_length=6000)
    scope: str = Field(default='',max_length=3000)
    aspects: list[Aspect] = Field(min_length=1,max_length=100)

class Document(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    text: str = Field(min_length=1,max_length=24000)

class MatchRequest(BaseModel):
    documents: list[Document] = Field(min_length=1,max_length=100)
    requirements: list[Requirement] = Field(min_length=1,max_length=100)
    question_language: Literal['zh','en'] = 'zh'
    question_batch: int = Field(default=10,ge=1,le=100)
    threshold: float = Field(default=.8,gt=.5,le=1)
    @model_validator(mode='after')
    def check(self):
        for ids in ([d.id for d in self.documents],[r.id for r in self.requirements]):
            if len(ids)!=len(set(ids)): raise ValueError('duplicate IDs')
        for r in self.requirements:
            ids=[a.id for a in r.aspects]
            if len(ids)!=len(set(ids)): raise ValueError('duplicate aspect IDs')
        if len(self.documents)*sum(len(r.aspects) for r in self.requirements)>10000:
            raise ValueError('maximum 10000 decision pairs per synchronous request')
        return self

class Backend(Protocol):
    name: str
    max_questions: int
    def predict(self, state: str, questions: dict[str,dict]) -> dict[str,float]: ...

class SystemOneBackend:
    def __init__(self, url: str, key: str='', *, provider: Literal['kev','clef']='kev', model: str|None=None, transport=None):
        if provider not in ('kev','clef'): raise ValueError('unsupported provider')
        u=urlsplit(url)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError('invalid configured backend URL')
        if u.scheme=='http' and u.hostname not in ('127.0.0.1','localhost','::1'):
            raise ValueError('remote backend requires HTTPS')
        self.name=provider+'-systemone'
        self.model=model or ('kev-latest' if provider=='kev' else 'clef-flash')
        self.max_questions=100 if provider=='kev' else 64
        self.url=url.rstrip('/')+'/v1/systemone'
        self.client=httpx.Client(timeout=120,headers={'Authorization':'Bearer '+key} if key else {},transport=transport,follow_redirects=False,trust_env=False)
    def close(self): self.client.close()
    def predict(self,state,questions):
        if not 1<=len(questions)<=self.max_questions: raise ValueError('question count exceeds configured limit')
        response=self.client.post(self.url,json={'model':self.model,'state':state,'questions':questions})
        response.raise_for_status()
        payload=response.json()
        if payload.get('truncated'): raise ValueError('backend truncated state')
        answers=payload['answers']
        if set(answers)!=set(questions): raise ValueError('incomplete or unexpected answers')
        scores={}
        for qid,a in answers.items():
            p=a['noul']
            if a.get('type')!='noul' or isinstance(p,bool) or not isinstance(p,(int,float)) or not math.isfinite(p) or not 0<=p<=1:
                raise ValueError('invalid decision probability')
            scores[qid]=float(p)
        return scores

def configured_backend(provider=None):
    provider=provider or os.getenv('DME_BACKEND','kev')
    if provider not in ('kev','clef'): raise ValueError('unsupported backend')
    prefix=provider.upper()
    return SystemOneBackend(os.getenv(prefix+'_URL','http://127.0.0.1:'+('8008' if provider=='kev' else '8009')),
                            os.getenv(prefix+'_API_KEY',''),provider=provider,model=os.getenv(prefix+'_MODEL') or None)

def compile_questions(requirements, language='zh'):
    rows=[]
    for r in requirements:
        for a in r.aspects:
            qid=f'q{len(rows):04d}'
            instruction=(f'僅依原文判斷是否有實質資訊符合蒐集面向。'
                         f'要項：{r.title}\n背景（只供理解）：{r.background}\n'
                         f'範圍限制：{r.scope}\n蒐集面向：{a.focus}\n'
                         '僅提及相同關鍵字、背景或不符合限制不算命中；否定或未證實消息依面向定義判斷。')
            if language=='en':
                instruction=('Based solely on the supplied text, determine whether substantive information meets the collection aspect.\n'
                             f'Requirement: {r.title}\nBackground (context only): {r.background}\n'
                             f'Scope: {r.scope}\nCollection aspect: {a.focus}\n'
                             'Shared keywords, background alone, or information outside the scope do not count. Evaluate denials and unverified claims according to the aspect definition.')
            rows.append((qid,r,a,{'type':'noul','instructions':instruction}))
    return rows

def match(req: MatchRequest, backend: Backend, *, reverse_questions=False):
    rows=compile_questions(req.requirements,req.question_language)
    if reverse_questions: rows.reverse()
    if req.question_batch>backend.max_questions: raise ValueError('requested batch exceeds backend limit')
    start=time.perf_counter(); calls=0; results=[]
    for doc in req.documents:
        decisions=[]
        for i in range(0,len(rows),req.question_batch):
            group=rows[i:i+req.question_batch]
            q={qid:question for qid,_,_,question in group}
            scores=backend.predict(doc.text,q); calls+=1
            if set(scores)!=set(q): raise ValueError('backend returned incomplete decisions')
            for qid,r,a,_ in group:
                p=scores[qid]
                if isinstance(p,bool) or not math.isfinite(p) or not 0<=p<=1: raise ValueError('invalid score')
                status='relevant' if p>=req.threshold else 'not_relevant' if p<=1-req.threshold else 'uncertain'
                decisions.append({'requirement_id':r.id,'aspect_id':a.id,'score':p,'status':status,
                                  'units':a.units if status=='relevant' else []})
        hits=sorted({d['requirement_id'] for d in decisions if d['status']=='relevant'})
        results.append({'document_id':doc.id,'matched_requirements':hits,'decisions':decisions})
    return {'backend':backend.name,'question_batch':req.question_batch,'question_language':req.question_language,'requests':calls,'pairs':len(rows)*len(req.documents),
            'elapsed_seconds':time.perf_counter()-start,'results':results}
