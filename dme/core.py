from __future__ import annotations
import math
import os
import time
from datetime import date
from typing import Protocol, Literal
from urllib.parse import urlsplit
import httpx
from .chunks import Chunk, split_text
from .model_usage import UsageCollector, observe_call
from .batch_dispatch import EnvelopeBackend, dispatch_batches
from .context_budget import MAX_CONTEXT
from .native_model_contract import QUESTION_CAPS, validate_d3_tag, validate_d3_endpoint
from .shadow_evidence import MAX_SHADOW_PAIRS, refine, audit_windows, sample_negative
from .shared_audit import audit_shared_windows
from .shared_grouped_audit import audit_shared_grouped
from .evidence_diagnostics import diagnose_evidence
from .evidence_recovery import recover_evidence, MAX_RECOVERY_QUESTIONS
from .document_scheduler import schedule_documents, MAX_DOCUMENT_CONCURRENCY
from pydantic import BaseModel, Field, model_validator

class Aspect(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    focus: str = Field(min_length=1,max_length=3000)
    units: list[str] = Field(default_factory=list,max_length=20)

RAW_FOCUS='Overall collection relevance (uncompiled)'
WHOLE_DOC_MAX_CHARS=24000
MAX_SYNC_DOCUMENTS=100
MAX_SYNC_WINDOW_PAIRS=10000
MAX_ASYNC_DOCUMENTS=1000
MAX_ASYNC_WINDOW_PAIRS=100000

def document_windows(doc: Document, document_mode: str, chunk_chars: int, chunk_overlap: int) -> tuple[list[Chunk], bool]:
    use_chunked=document_mode=='chunked' or (document_mode=='auto' and len(doc.text)>WHOLE_DOC_MAX_CHARS)
    if use_chunked:
        return split_text(doc.text,chunk_chars,chunk_overlap), True
    return [Chunk(0,len(doc.text),doc.text)], False

class Requirement(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    title: str = Field(min_length=1,max_length=300)
    background: str = Field(default='',max_length=6000)
    scope: str = Field(default='',max_length=3000)
    aspects: list[Aspect] = Field(min_length=1,max_length=100)
    raw_text: str | None = Field(default=None,min_length=1,max_length=10000)
    reference_date: date | None = None
    @model_validator(mode='before')
    @classmethod
    def normalize_simple_text(cls,data):
        if isinstance(data,dict) and 'text' in data:
            if any(k in data for k in ('raw_text','background','scope','aspects')):
                raise ValueError('shorthand requirement text cannot be combined with raw_text, background, scope, or aspects')
            normalized=dict(data)
            normalized['raw_text']=normalized.pop('text')
            if 'title' not in normalized or normalized['title'] is None:
                ident=normalized.get('id')
                normalized['title']=ident if isinstance(ident,str) and ident.strip() else '原始蒐集要項'
            normalized['aspects']=[{'id':'overall','focus':RAW_FOCUS}]
            return normalized
        return data
    @model_validator(mode='after')
    def validate_raw(self):
        if self.raw_text is not None:
            if not self.raw_text.strip() or self.background or self.scope or self.aspects!=[Aspect(id='overall',focus=RAW_FOCUS)]:
                raise ValueError('raw requirement must contain unmodified source and one unrouted overall aspect')
        elif self.reference_date is not None:
            raise ValueError('reference_date currently applies only to raw requirements')
        return self

class Document(BaseModel):
    id: str = Field(min_length=1,max_length=100)
    text: str = Field(min_length=1,max_length=120000)

class MatchRequest(BaseModel):
    documents: list[Document] = Field(min_length=1,max_length=MAX_SYNC_DOCUMENTS)
    requirements: list[Requirement] = Field(min_length=1,max_length=100)
    question_language: Literal['zh','en'] = 'zh'
    question_batch: int = Field(default=10,ge=1,le=100)
    batch_payload_budget_bytes: int | None = Field(default=None,ge=256,le=MAX_CONTEXT,strict=True)
    threshold: float = Field(default=.8,gt=.5,le=1)
    document_mode: Literal['whole','chunked','auto'] = 'whole'
    evidence_mode: Literal['off','shadow','shadow_audit','shadow_grouped','shadow_shared','shadow_shared_grouped'] = 'off'
    audit_max_windows: int = Field(default=2,ge=1,le=4,strict=True)
    audit_question_budget: int = Field(default=54,ge=1,le=108,strict=True)
    audit_negative_percent: int = Field(default=10,ge=0,le=100,strict=True)
    recovery_question_budget: int = Field(default=0,ge=0,le=MAX_RECOVERY_QUESTIONS,strict=True)
    collect_model_usage: bool = Field(default=False,strict=True)
    chunk_chars: int = Field(default=4000,ge=1000,le=8000)
    chunk_overlap: int = Field(default=400,ge=0,le=999)
    @classmethod
    def _max_window_pairs(cls) -> int:
        return MAX_SYNC_WINDOW_PAIRS
    @model_validator(mode='after')
    def check(self):
        if self.recovery_question_budget and self.evidence_mode not in ('shadow_audit','shadow_grouped','shadow_shared','shadow_shared_grouped'):
            raise ValueError('recovery requires a multi-window audit mode')
        for ids in ([d.id for d in self.documents],[r.id for r in self.requirements]):
            if len(ids)!=len(set(ids)): raise ValueError('duplicate IDs')
        for r in self.requirements:
            ids=[a.id for a in r.aspects]
            if len(ids)!=len(set(ids)): raise ValueError('duplicate aspect IDs')
        if self.document_mode=='whole' and any(len(d.text)>WHOLE_DOC_MAX_CHARS for d in self.documents):
            raise ValueError('whole document length exceeds 24000 characters; use explicit chunked mode')
        if self.chunk_overlap>self.chunk_chars//2: raise ValueError('chunk overlap must not exceed half the window')
        aspect_count=sum(len(r.aspects) for r in self.requirements)
        windows=sum(len(document_windows(d,self.document_mode,self.chunk_chars,self.chunk_overlap)[0]) for d in self.documents)
        limit=self._max_window_pairs()
        if windows*aspect_count>limit:
            scope='synchronous' if limit==MAX_SYNC_WINDOW_PAIRS else 'asynchronous'
            raise ValueError(f'maximum {limit} actual window/aspect pairs per {scope} request')
        if self.evidence_mode!='off' and len(self.documents)*aspect_count>MAX_SHADOW_PAIRS:
            raise ValueError('shadow evidence pair budget exceeded')
        return self

class AsyncMatchRequest(MatchRequest):
    documents: list[Document] = Field(min_length=1,max_length=MAX_ASYNC_DOCUMENTS)
    @classmethod
    def _max_window_pairs(cls) -> int:
        return MAX_ASYNC_WINDOW_PAIRS
    @model_validator(mode='after')
    def check_per_document_budget(self):
        aspect_count=sum(len(r.aspects) for r in self.requirements)
        for d in self.documents:
            w=len(document_windows(d,self.document_mode,self.chunk_chars,self.chunk_overlap)[0])
            if w*aspect_count>MAX_SYNC_WINDOW_PAIRS:
                raise ValueError('single document exceeds 10000 actual window/aspect pairs')
        return self

class Backend(Protocol):
    name: str
    max_questions: int
    def predict(self, state: str, questions: dict[str,dict]) -> dict[str,float]: ...

class SystemOneBackend:
    # httpx.Client supports sharing between threads; provider throughput remains unverified.
    supports_parallel_documents = True
    def __init__(self, url: str, key: str='', *, provider: Literal['kev','clef','d3']='kev', model: str|None=None, transport=None, benchmark_trusted_lan_http=False, benchmark_d3=False):
        if provider not in QUESTION_CAPS: raise ValueError('unsupported provider')
        if provider=='d3':
            if not benchmark_d3 or key:
                raise ValueError('D3 is enabled only for explicit operator benchmark testing')
            validate_d3_tag(model)
            url=validate_d3_endpoint(url,trusted_lan_http=benchmark_trusted_lan_http)
        elif benchmark_d3:
            raise ValueError('D3 benchmark flag requires D3 provider')
        u=urlsplit(url)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError('invalid configured backend URL')
        if benchmark_trusted_lan_http:
            # Explicit synthetic operator benchmark only. No normal service/profile
            # configuration exposes this flag; never send an API key over LAN HTTP.
            from .benchmark_connection import benchmark_endpoint
            benchmark_endpoint(url,trusted_lan_http=True)
            if u.scheme=='http' and u.hostname not in ('127.0.0.1','localhost','::1') and key:
                raise ValueError('credentials prohibited over benchmark LAN HTTP')
        elif u.scheme=='http' and u.hostname not in ('127.0.0.1','localhost','::1'):
            raise ValueError('remote backend requires HTTPS')
        self.name=provider+'-systemone'
        self.model=model or ('kev-latest' if provider=='kev' else 'clef-flash')
        self.max_questions=QUESTION_CAPS[provider]
        self.url=url.rstrip('/')+'/v1/systemone'
        self.client=httpx.Client(timeout=120,headers={'Authorization':'Bearer '+key} if key else {},transport=transport,follow_redirects=False,trust_env=False)
    def close(self): self.client.close()
    def _send(self,state,questions):
        response=self.client.post(self.url,json={'model':self.model,'state':state,'questions':questions})
        response.raise_for_status()
        return response.json()
    def predict_typed(self,state,questions):
        """Experimental mixed noul/choice path; usage observation is opt-in."""
        from .evidence_probe import validate_answers
        if not 1<=len(questions)<=self.max_questions:
            raise ValueError('question count exceeds configured limit')
        def validate(payload):
            if payload.get('truncated'): raise ValueError('backend truncated state')
            return validate_answers(questions,payload['answers'])
        return observe_call(self.model,state,questions,'typed',
                            lambda:self._send(state,questions),validate)
    def predict(self,state,questions):
        if not 1<=len(questions)<=self.max_questions:
            raise ValueError('question count exceeds configured limit')
        def validate(payload):
            if payload.get('truncated'): raise ValueError('backend truncated state')
            answers=payload['answers']
            if set(answers)!=set(questions): raise ValueError('incomplete or unexpected answers')
            scores={}
            for qid,a in answers.items():
                p=a['noul']
                if a.get('type')!='noul' or isinstance(p,bool) or not isinstance(p,(int,float)) or not 0<=p<=1 or not math.isfinite(p):
                    raise ValueError('invalid decision probability')
                scores[qid]=float(p)
            return scores
        return observe_call(self.model,state,questions,'baseline',
                            lambda:self._send(state,questions),validate)

def configured_backend(provider=None):
    provider=provider or os.getenv('DME_BACKEND','kev')
    if provider not in ('kev','clef'): raise ValueError('unsupported backend')
    prefix=provider.upper()
    config_path=os.getenv('DME_CONFIG')
    if config_path:
        from pathlib import Path
        from .model_profiles import load_profiles, checked_url
        from .service_budget import ServicePolicy
        try:
            profiles,_=load_profiles(Path(config_path))
            profile=profiles.models[profiles.default_models[provider]]
            per_endpoint=min(profile.workers_per_endpoint,profile.max_concurrent_per_endpoint)
            url=checked_url(os.getenv(prefix+'_URL',profile.base_url),active=True)
            urls=[url] if prefix+'_URL' in os.environ else [url,*profile.additional_base_urls]
            model=os.getenv(prefix+'_MODEL') or profile.model_name
            if len(urls)>1 and model!=profile.model_name:
                raise ValueError('model override requires explicit single endpoint')
            policy=ServicePolicy(profiles.execution.document_concurrency,
                                 profiles.execution.question_batch,
                                 profiles.execution.execution_budget_capacity,
                                 min(16,len(urls)*per_endpoint))
            if policy.question_batch>profile.max_questions:
                raise ValueError('configured default batch exceeds backend limit')
            clients=[]
            try:
                for endpoint in urls:
                    client=SystemOneBackend(checked_url(endpoint,active=True),os.getenv(prefix+'_API_KEY',''),
                                            provider=provider,model=model)
                    clients.append(client)
                    client.max_questions=profile.max_questions
                if len(clients)==1:
                    backend=clients[0]
                else:
                    from .endpoint_pool import EndpointPool
                    backend=EndpointPool(clients,per_endpoint=per_endpoint,
                                         total=policy.execution_budget_capacity)
                backend.service_policy=policy
                return backend
            except BaseException:
                for client in clients:
                    client.close()
                raise
        except Exception:
            raise ValueError('invalid DME model profile configuration') from None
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
            if r.raw_text is not None:
                anchor=r.reference_date.isoformat() if r.reference_date else None
                if language=='en':
                    instruction=('Decide whether the supplied document contains substantive information responsive to the collection intent below. '
                                 'Background mentions alone are not a match; do not require every topic to appear together. '
                                 'Do not perform the requested synthesis or infer department assignments. '
                                 'Relative time must be interpreted against the requirement reference date if known; otherwise do not assume a date.\n'
                                 f'Reference date: {anchor or "unspecified"}\nOriginal requirement (unchanged):\n{r.raw_text}')
                else:
                    instruction=('判斷供應的文本是否包含符合下列原始蒐集意圖的實質資訊。'
                                 '僅背景相似不算命中；不要求同篇文本包含所有面向。'
                                 '不執行綜合研析任務、不推定分工。相對日期依要項參考日期理解；未知時不得自行假定。\n'
                                 f'要項參考日期：{anchor or "未提供"}\n原始要項（未改寫）：\n{r.raw_text}')
            rows.append((qid,r,a,{'type':'noul','instructions':instruction}))
    return rows

def match(req: MatchRequest, backend: Backend, *, reverse_questions=False, document_concurrency=1, collect_document_timing=False):
    rows=compile_questions(req.requirements,req.question_language)
    if reverse_questions: rows.reverse()
    if req.question_batch>backend.max_questions: raise ValueError('requested batch exceeds backend limit')
    if type(document_concurrency) is not int or not 1<=document_concurrency<=MAX_DOCUMENT_CONCURRENCY:
        raise ValueError('invalid document concurrency')
    if document_concurrency>1 and getattr(backend,'supports_parallel_documents',False) is not True:
        raise ValueError('backend parallel document calls not enabled')
    if req.evidence_mode!='off' and not callable(getattr(backend,'predict_typed',None)):
        raise ValueError('shadow evidence requires typed backend')
    if req.batch_payload_budget_bytes is not None:
        backend=EnvelopeBackend(backend,req.batch_payload_budget_bytes)
    start=time.perf_counter()
    def process_document(doc):
        doc_start=time.perf_counter()
        calls=0; evaluated=0; evidence_calls=0; evidence_questions=0; evidence_failed=0; negative_audited=0; negative_candidates=0; incomplete_pairs=0
        windows,use_chunked=document_windows(doc,req.document_mode,req.chunk_chars,req.chunk_overlap)
        scored={qid:[] for qid,_,_,_ in rows}
        for window in windows:
            all_questions={qid:question for qid,_,_,question in rows}
            for q in dispatch_batches(backend,window.text,all_questions,req.question_batch):
                scores=backend.predict(window.text,q); calls+=1; evaluated+=len(q)
                if set(scores)!=set(q): raise ValueError('backend returned incomplete decisions')
                for qid in q:
                    p=scores[qid]
                    if isinstance(p,bool) or not isinstance(p,(float,int)) or not math.isfinite(p) or not 0<=p<=1: raise ValueError('invalid score')
                    scored[qid].append((float(p),window))
        decisions=[]
        shared_tasks=[]
        shared_decisions=[]
        for qid,r,a,question in rows:
            ranked=sorted(scored[qid],key=lambda item:(-item[0],item[1].start))
            p=ranked[0][0]
            status='relevant' if p>=req.threshold else 'not_relevant' if p<=1-req.threshold and len(windows)==1 else 'uncertain'
            decision={'requirement_id':r.id,'aspect_id':a.id,'score':p,'status':status,
                      'units':a.units if status=='relevant' else []}
            if r.raw_text is not None:
                decision['requirement_mode']='raw_direct'
                decision['routing_status']='not_compiled'
                decision['reference_date']=r.reference_date.isoformat() if r.reference_date else None
            if use_chunked:
                decision['score_aggregation']='max_window'
                decision['evidence_candidates']=[{'char_start':w.start,'char_end':w.end,'text':w.text,'score':s}
                                                  for s,w in ranked[:3] if s>=req.threshold]
            if req.evidence_mode=='shadow':
                if status=='not_relevant':
                    decision['passage_evidence']={'status':'skipped_baseline_negative','coverage':'none','evidence_candidates':[]}
                else:
                    shadow=refine(backend,ranked[0][1],question['instructions'],threshold=req.threshold,question_batch=req.question_batch)
                    decision['passage_evidence']=shadow
                    evidence_calls+=shadow['requests_attempted']
                    evidence_questions+=shadow['questions_attempted']
                    evidence_failed+=int(shadow['status']=='failed')
            elif req.evidence_mode in ('shadow_audit','shadow_grouped'):
                selected=status!='not_relevant' or sample_negative(doc.id,r.id,a.id,req.audit_negative_percent)
                if not selected:
                    decision['passage_evidence']={'status':'skipped_negative_sample','coverage':'none','evidence_candidates':[]}
                else:
                    audit=audit_windows(backend,ranked,question['instructions'],threshold=req.threshold,
                                        question_batch=req.question_batch,max_windows=req.audit_max_windows,
                                        question_budget=req.audit_question_budget,
                                        grouped=req.evidence_mode=='shadow_grouped')
                    decision['passage_evidence']=audit
                    evidence_calls+=audit['requests_attempted']
                    evidence_questions+=audit['questions_attempted']
                    evidence_failed+=int(audit['windows_failed']>0)
                    incomplete_pairs+=int(audit['coverage']!='all_baseline_windows_checked')
                    if status=='not_relevant':
                        negative_audited+=int(audit['probes_completed']>0)
                        negative_candidates+=int(bool(audit['evidence_candidates']))
            elif req.evidence_mode in ('shadow_shared','shadow_shared_grouped'):
                if status=='not_relevant' and not sample_negative(doc.id,r.id,a.id,req.audit_negative_percent):
                    decision['passage_evidence']={'status':'skipped_negative_sample','coverage':'none','evidence_candidates':[]}
                else:
                    shared_tasks.append((ranked,question['instructions']))
                    shared_decisions.append(decision)
            decisions.append(decision)
        if shared_tasks:
            dispatch=audit_shared_grouped if req.evidence_mode=='shadow_shared_grouped' else audit_shared_windows
            audits,evidence_calls,evidence_questions=dispatch(
                backend,shared_tasks,threshold=req.threshold,question_batch=req.question_batch,
                max_windows=req.audit_max_windows,question_budget=req.audit_question_budget)
            for decision,audit in zip(shared_decisions,audits):
                decision['passage_evidence']=audit
                evidence_failed+=int(audit['windows_failed']>0)
                incomplete_pairs+=int(audit['coverage']!='all_baseline_windows_checked')
                if decision['status']=='not_relevant':
                    negative_audited+=int(audit['probes_completed']>0)
                    negative_candidates+=int(bool(audit['evidence_candidates']))
        for (_,r,a,question),decision in zip(rows,decisions):
            if 'passage_evidence' in decision:
                decision['evidence_diagnostics']=diagnose_evidence(decision['status'],decision['passage_evidence'])
                if req.recovery_question_budget:
                    decision['evidence_recovery']=recover_evidence(
                        backend,doc.text,question['instructions'],decision['status'],
                        decision['passage_evidence'],decision['evidence_diagnostics'],
                        threshold=req.threshold,question_batch=req.question_batch,
                        question_budget=req.recovery_question_budget)
        hits=sorted({d['requirement_id'] for d in decisions if d['status']=='relevant'})
        result={'document_id':doc.id,'matched_requirements':hits,'decisions':decisions}
        if req.document_mode=='chunked': result['window_count']=len(windows)
        elif req.document_mode=='auto':
            result['window_count']=len(windows)
            result['chunked']=use_chunked
        return result,calls,evaluated,time.perf_counter()-doc_start,evidence_calls,evidence_questions,evidence_failed,negative_audited,negative_candidates,incomplete_pairs
    usage=UsageCollector() if req.collect_model_usage else None
    def observed_document(doc):
        with usage.activate():
            return process_document(doc)
    completed=schedule_documents(req.documents,observed_document if usage is not None else process_document,
                                 concurrency=document_concurrency)
    results=[r[0] for r in completed]
    calls=sum(r[1] for r in completed)
    evaluated=sum(r[2] for r in completed)
    response={'backend':backend.name,'question_batch':req.question_batch,'question_language':req.question_language,
            'document_mode':req.document_mode,'requests':calls,'pairs':len(rows)*len(req.documents),
            'evaluated_window_pairs':evaluated,'elapsed_seconds':time.perf_counter()-start,'results':results}
    if req.batch_payload_budget_bytes is not None:
        response['batch_payload_budget_bytes']=req.batch_payload_budget_bytes
        response['batch_capacity_basis']='canonical_utf8_bytes_not_tokens'
    if req.evidence_mode!='off':
        response.update(evidence_mode=req.evidence_mode, evidence_requests_attempted=sum(r[4] for r in completed),
                        evidence_questions_attempted=sum(r[5] for r in completed),
                        evidence_failed_pairs=sum(r[6] for r in completed))
        response['requests']+=response['evidence_requests_attempted']
    if req.evidence_mode in ('shadow_audit','shadow_grouped','shadow_shared','shadow_shared_grouped'):
        response.update(evidence_negative_pairs_audited=sum(r[7] for r in completed),
                        evidence_negative_pairs_with_candidates=sum(r[8] for r in completed),
                        evidence_incomplete_pairs=sum(r[9] for r in completed))
    if req.evidence_mode in ('shadow_shared','shadow_shared_grouped'):
        response['evidence_request_accounting']='physical_shared_batches'
    if req.recovery_question_budget:
        recovery=[d['evidence_recovery'] for result in results for d in result['decisions']]
        response.update(recovery_question_budget=req.recovery_question_budget,
                        recovery_requests_attempted=sum(x['requests_attempted'] for x in recovery),
                        recovery_questions_attempted=sum(x['questions_attempted'] for x in recovery),
                        recovery_attempted_pairs=sum(x['requests_attempted']>0 for x in recovery),
                        recovery_candidate_pairs=sum(x['status']=='candidate_found' for x in recovery),
                        recovery_failed_pairs=sum(x['status']=='failed' for x in recovery))
        response['requests']+=response['recovery_requests_attempted']
        response['evidence_requests_attempted']+=response['recovery_requests_attempted']
        response['evidence_questions_attempted']+=response['recovery_questions_attempted']
    if usage is not None:
        response['model_usage']=usage.snapshot()
    if document_concurrency>1 or collect_document_timing:
        response['document_concurrency']=document_concurrency
        response['document_service_seconds']=[r[3] for r in completed]
    return response
