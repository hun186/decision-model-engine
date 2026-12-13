"""Simplified service-to-service screening endpoints (sync + large-batch async)."""
from __future__ import annotations
import hmac
from datetime import date
from typing import Literal
from fastapi import APIRouter, Header, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator
from .batch_dispatch import PayloadLimitError
from .core import (
    AsyncMatchRequest,
    MAX_ASYNC_DOCUMENTS,
    MAX_SYNC_DOCUMENTS,
    MatchRequest,
    match,
)

router = APIRouter(tags=['simple-integration'])


class SimpleDocument(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=120000)


class SimpleRequirement(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=10000)
    reference_date: date | None = None


class ScreenRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    documents: list[SimpleDocument] = Field(min_length=1, max_length=MAX_SYNC_DOCUMENTS)
    requirements: list[SimpleRequirement] = Field(min_length=1, max_length=100)
    threshold: float = Field(default=0.8, gt=0.5, le=1.0)
    document_mode: Literal['auto', 'whole', 'chunked'] = 'auto'
    chunk_chars: int = Field(default=4000, ge=1000, le=8000)
    chunk_overlap: int = Field(default=400, ge=0, le=999)
    question_language: Literal['zh', 'en'] = 'zh'
    question_batch: int = Field(default=10, ge=1, le=100)
    _match_request: MatchRequest | None = PrivateAttr(default=None)

    def _request_model(self) -> type[MatchRequest]:
        return MatchRequest

    def _build_match_request(self) -> MatchRequest:
        payload = {
            'documents': [{'id': d.id, 'text': d.text} for d in self.documents],
            'requirements': [
                {
                    'id': r.id,
                    'text': r.text,
                    **({'reference_date': r.reference_date} if r.reference_date is not None else {}),
                }
                for r in self.requirements
            ],
            'threshold': self.threshold,
            'document_mode': self.document_mode,
            'chunk_chars': self.chunk_chars,
            'chunk_overlap': self.chunk_overlap,
            'question_language': self.question_language,
        }
        # Only forward question_batch when explicitly set so ServicePolicy YAML defaults still apply.
        if 'question_batch' in self.model_fields_set:
            payload['question_batch'] = self.question_batch
        return self._request_model().model_validate(payload)

    @model_validator(mode='after')
    def validate_core_contract(self):
        self._match_request = self._build_match_request()
        return self

    def to_match_request(self) -> MatchRequest:
        return self._match_request if self._match_request is not None else self._build_match_request()


class SingleScreenRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    document_id: str = Field(min_length=1, max_length=100)
    document_text: str = Field(min_length=1, max_length=120000)
    requirements: list[SimpleRequirement] = Field(min_length=1, max_length=100)
    threshold: float = Field(default=0.8, gt=0.5, le=1.0)
    document_mode: Literal['auto', 'whole', 'chunked'] = 'auto'
    chunk_chars: int = Field(default=4000, ge=1000, le=8000)
    chunk_overlap: int = Field(default=400, ge=0, le=999)
    question_language: Literal['zh', 'en'] = 'zh'
    question_batch: int = Field(default=10, ge=1, le=100)
    _screen_request: ScreenRequest | None = PrivateAttr(default=None)

    def _build_screen_request(self) -> ScreenRequest:
        payload = {
            'documents': [{'id': self.document_id, 'text': self.document_text}],
            'requirements': [
                {
                    'id': r.id,
                    'text': r.text,
                    **({'reference_date': r.reference_date} if r.reference_date is not None else {}),
                }
                for r in self.requirements
            ],
            'threshold': self.threshold,
            'document_mode': self.document_mode,
            'chunk_chars': self.chunk_chars,
            'chunk_overlap': self.chunk_overlap,
            'question_language': self.question_language,
        }
        if 'question_batch' in self.model_fields_set:
            payload['question_batch'] = self.question_batch
        return ScreenRequest.model_validate(payload)

    @model_validator(mode='after')
    def validate_screen_contract(self):
        self._screen_request = self._build_screen_request()
        return self

    def to_screen_request(self) -> ScreenRequest:
        return self._screen_request if self._screen_request is not None else self._build_screen_request()


class AsyncScreenRequest(ScreenRequest):
    documents: list[SimpleDocument] = Field(min_length=1, max_length=MAX_ASYNC_DOCUMENTS)

    def _request_model(self) -> type[MatchRequest]:
        return AsyncMatchRequest


def format_screen_response(result: dict, *, threshold: float) -> dict:
    matches = []
    for doc_res in result['results']:
        doc_id = doc_res['document_id']
        chunked = bool(doc_res.get('chunked', result['document_mode'] == 'chunked'))
        window_count = int(doc_res.get('window_count', 1))
        for dec in doc_res['decisions']:
            matches.append({
                'document_id': doc_id,
                'requirement_id': dec['requirement_id'],
                'score': dec['score'],
                'status': dec['status'],
                'chunked': chunked,
                'window_count': window_count,
                'reference_date': dec.get('reference_date'),
                'evidence_candidates': dec.get('evidence_candidates', []),
            })
    return {
        'backend': result['backend'],
        'document_mode': result['document_mode'],
        'question_language': result['question_language'],
        'threshold': threshold,
        'pairs': result['pairs'],
        'requests': result['requests'],
        'evaluated_window_pairs': result['evaluated_window_pairs'],
        'elapsed_seconds': result['elapsed_seconds'],
        'matches': matches,
    }


def _require_key(request: Request, authorization: str) -> None:
    if not hmac.compare_digest(authorization.encode(), ('Bearer ' + request.app.state.key).encode()):
        raise HTTPException(401, 'Unauthorized')


@router.post('/v1/screen')
def screen_sync(req: ScreenRequest, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    state = request.app.state
    try:
        prepared = state.policy.prepare(req.to_match_request(), state.backend)
    except ValueError:
        raise HTTPException(422, 'Question batch exceeds backend limit') from None
    if not state.lock.acquire(blocking=False):
        raise HTTPException(429, 'Worker busy; retry later')
    try:
        raw_result = match(prepared, state.backend, document_concurrency=state.policy.effective_width)
        return format_screen_response(raw_result, threshold=req.threshold)
    except PayloadLimitError:
        raise HTTPException(422, 'Input exceeds selected payload budget; reduce window size or revise budget') from None
    except Exception:
        raise HTTPException(502, 'Decision backend failed; no partial results accepted') from None
    finally:
        state.lock.release()


@router.post('/v1/screen/one')
def screen_single_document(req: SingleScreenRequest, request: Request, authorization: str = Header(default='')):
    return screen_sync(req.to_screen_request(), request, authorization)


@router.get('/v1/screen/jobs')
def list_screen_jobs(response: Response, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    response.headers['Cache-Control'] = 'no-store'
    return {
        'scope': 'process_local_in_memory',
        'jobs': request.app.state.jobs.list_jobs(expected_format='screen'),
    }


@router.post('/v1/screen/jobs', status_code=202)
def submit_screen_job(req: AsyncScreenRequest, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    threshold = req.threshold
    try:
        return request.app.state.jobs.submit(
            req.to_match_request(),
            result_format='screen',
            result_formatter=lambda result: format_screen_response(result, threshold=threshold),
        )
    except OverflowError:
        raise HTTPException(429, 'Job queue full') from None
    except ValueError:
        raise HTTPException(422, 'Question batch exceeds backend limit') from None


@router.get('/v1/screen/jobs/{job_id}')
def screen_job_status(job_id: str, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    try:
        return request.app.state.jobs.status(job_id, expected_format='screen')
    except KeyError:
        raise HTTPException(404, 'Job not found') from None


@router.get('/v1/screen/jobs/{job_id}/result')
def screen_job_result(job_id: str, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    try:
        return request.app.state.jobs.result(job_id, expected_format='screen')
    except KeyError:
        raise HTTPException(404, 'Job not found') from None
    except RuntimeError:
        raise HTTPException(409, 'Complete result unavailable') from None


@router.post('/v1/screen/jobs/{job_id}/cancel', status_code=202)
def cancel_screen_job(job_id: str, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    try:
        return request.app.state.jobs.cancel_job(job_id, expected_format='screen')
    except KeyError:
        raise HTTPException(404, 'Job not found') from None
