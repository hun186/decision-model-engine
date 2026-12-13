"""HTTP Excel (.xlsx) import, template, and result export endpoints reusing dme.excel_io."""
from __future__ import annotations
import hmac
import io
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Header, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from .core import MatchRequest

router = APIRouter(tags=['excel'])

XLSX_MEDIA_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
MAX_XLSX_BYTES = 5 * 1024 * 1024


def _require_key(request: Request, authorization: str) -> None:
    if not hmac.compare_digest(authorization.encode(), ('Bearer ' + request.app.state.key).encode()):
        raise HTTPException(401, 'Unauthorized')


def _excel_io():
    try:
        from . import excel_io
        return excel_io
    except ImportError:
        raise HTTPException(501, 'Excel support requires optional openpyxl dependency') from None


def _workbook_response(wb, filename: str) -> Response:
    buf = io.BytesIO()
    try:
        wb.save(buf)
    finally:
        wb.close()
    return Response(
        content=buf.getvalue(),
        media_type=XLSX_MEDIA_TYPE,
        headers={
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
            'Content-Disposition': f'attachment; filename="{filename}"',
        },
    )


def _parse_excel_bytes(
    excel_io,
    payload: bytes,
    *,
    question_batch: int,
    threshold: float,
    question_language: str,
    document_mode: str,
) -> dict:
    from openpyxl.utils.exceptions import InvalidFileException

    with tempfile.TemporaryDirectory(prefix='dme-xlsx-') as tmpdir:
        path = Path(tmpdir) / 'upload.xlsx'
        path.write_bytes(payload)
        try:
            req = excel_io.read_workbook(
                path,
                question_batch=question_batch,
                threshold=threshold,
                question_language=question_language,
                document_mode=document_mode,
            )
        except (ValueError, KeyError, TypeError, zipfile.BadZipFile, ET.ParseError, InvalidFileException, OSError):
            raise HTTPException(
                422,
                'Invalid Excel workbook; require unencrypted .xlsx with Documents, Requirements, Aspects text sheets',
            ) from None
    return req.model_dump(mode='json')


@router.post('/v1/excel/import')
async def import_excel(
    request: Request,
    authorization: str = Header(default=''),
    question_batch: int = Query(default=10, ge=1, le=100),
    threshold: float = Query(default=0.8, gt=0.5, le=1.0),
    question_language: Literal['zh', 'en'] = Query(default='zh'),
    document_mode: Literal['whole', 'chunked', 'auto'] = Query(default='whole'),
):
    _require_key(request, authorization)
    excel_io = _excel_io()
    chunks = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_XLSX_BYTES:
            raise HTTPException(413, 'Excel upload exceeds 5 MiB limit')
        chunks.append(chunk)
    if total == 0:
        raise HTTPException(422, 'Empty Excel upload')
    return await run_in_threadpool(
        _parse_excel_bytes,
        excel_io,
        b''.join(chunks),
        question_batch=question_batch,
        threshold=threshold,
        question_language=question_language,
        document_mode=document_mode,
    )


@router.post('/v1/excel/template')
def export_template_excel(req: MatchRequest, request: Request, authorization: str = Header(default='')):
    _require_key(request, authorization)
    excel_io = _excel_io()
    from openpyxl.utils.exceptions import IllegalCharacterError
    try:
        wb = excel_io.workbook_from_request(req)
    except (ValueError, IllegalCharacterError):
        raise HTTPException(
            422,
            'Request cannot be represented as structured Excel template (raw requirements, illegal XML control characters, or cell > 32767 chars)',
        ) from None
    return _workbook_response(wb, 'dme-template.xlsx')


def _job_result_excel(job_id: str, expected_format: str, request: Request, authorization: str) -> Response:
    _require_key(request, authorization)
    excel_io = _excel_io()
    from openpyxl.utils.exceptions import IllegalCharacterError
    try:
        result = request.app.state.jobs.result(job_id, expected_format=expected_format)
    except KeyError:
        raise HTTPException(404, 'Job not found') from None
    except RuntimeError:
        raise HTTPException(409, 'Complete result unavailable') from None
    try:
        wb = excel_io.results_workbook(result)
    except (ValueError, IllegalCharacterError):
        raise HTTPException(422, 'Result cannot be represented in Excel (cell limit or illegal XML control characters); export JSON instead') from None
    return _workbook_response(wb, 'dme-results.xlsx')


@router.get('/v1/jobs/{job_id}/result.xlsx')
def job_result_excel(job_id: str, request: Request, authorization: str = Header(default='')):
    return _job_result_excel(job_id, 'match', request, authorization)


@router.get('/v1/screen/jobs/{job_id}/result.xlsx')
def screen_job_result_excel(job_id: str, request: Request, authorization: str = Header(default='')):
    return _job_result_excel(job_id, 'screen', request, authorization)
