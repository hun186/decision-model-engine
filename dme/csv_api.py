"""Zero-dependency HTTP CSV result export endpoints for completed async jobs."""
from __future__ import annotations
import csv
import hmac
import io
import json
from fastapi import APIRouter, Header, HTTPException, Request, Response

router = APIRouter(tags=['csv'])

CSV_MEDIA_TYPE = 'text/csv; charset=utf-8'
CSV_HEADERS = (
    'document_id',
    'requirement_id',
    'aspect_id',
    'score',
    'status',
    'units',
    'evidence_count',
    'evidence_excerpts',
)
_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def _require_key(request: Request, authorization: str) -> None:
    if not hmac.compare_digest(authorization.encode(), ('Bearer ' + request.app.state.key).encode()):
        raise HTTPException(401, 'Unauthorized')


def _safe_csv_cell(value: str) -> str:
    """Neutralize spreadsheet formula-injection prefixes while preserving text."""
    if not value:
        return value
    stripped = value.lstrip(' \t\r\n')
    if value[0] in _FORMULA_PREFIXES or (stripped and stripped[0] in _FORMULA_PREFIXES):
        return "'" + value
    return value


def _iter_rows(result: dict):
    if not isinstance(result, dict) or ('results' not in result and 'matches' not in result):
        raise ValueError('expected results or matches in result payload')
    if 'matches' in result:
        for m in result['matches']:
            cands = m.get('evidence_candidates', [])
            yield (
                _safe_csv_cell(str(m['document_id'])),
                _safe_csv_cell(str(m['requirement_id'])),
                'overall',
                m['score'],
                _safe_csv_cell(str(m['status'])),
                '[]',
                len(cands),
                _safe_csv_cell(json.dumps(cands, ensure_ascii=False)) if cands else '',
            )
    else:
        for d in result['results']:
            for a in d['decisions']:
                cands = a.get('evidence_candidates', [])
                yield (
                    _safe_csv_cell(str(d['document_id'])),
                    _safe_csv_cell(str(a['requirement_id'])),
                    _safe_csv_cell(str(a['aspect_id'])),
                    a['score'],
                    _safe_csv_cell(str(a['status'])),
                    _safe_csv_cell(json.dumps(a.get('units', []), ensure_ascii=False)),
                    len(cands),
                    _safe_csv_cell(json.dumps(cands, ensure_ascii=False)) if cands else '',
                )


def results_csv_bytes(result: dict) -> bytes:
    """Serialize completed match or screen job result to UTF-8 BOM CSV bytes."""
    buf = io.StringIO(newline='')
    writer = csv.writer(buf, lineterminator='\r\n')
    writer.writerow(CSV_HEADERS)
    for row in _iter_rows(result):
        writer.writerow(row)
    return buf.getvalue().encode('utf-8-sig')


def _job_result_csv(job_id: str, expected_format: str, request: Request, authorization: str) -> Response:
    _require_key(request, authorization)
    try:
        result = request.app.state.jobs.result(job_id, expected_format=expected_format)
    except KeyError:
        raise HTTPException(404, 'Job not found') from None
    except RuntimeError:
        raise HTTPException(409, 'Complete result unavailable') from None
    try:
        payload = results_csv_bytes(result)
    except ValueError:
        raise HTTPException(422, 'Result cannot be serialized as CSV') from None
    return Response(
        content=payload,
        media_type=CSV_MEDIA_TYPE,
        headers={
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
            'Content-Disposition': 'attachment; filename="dme-results.csv"',
        },
    )


@router.get('/v1/jobs/{job_id}/result.csv')
def job_result_csv(job_id: str, request: Request, authorization: str = Header(default='')):
    return _job_result_csv(job_id, 'match', request, authorization)


@router.get('/v1/screen/jobs/{job_id}/result.csv')
def screen_job_result_csv(job_id: str, request: Request, authorization: str = Header(default='')):
    return _job_result_csv(job_id, 'screen', request, authorization)
