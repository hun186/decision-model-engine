import csv
import io
import json
import sys
import time
from fastapi.testclient import TestClient
from dme import api
from dme.csv_api import CSV_HEADERS, results_csv_bytes


class _StubBackend:
    name = 'kev'
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, score: float = 0.91):
        self.score = score

    def predict(self, state, questions):
        return {qid: self.score for qid in questions}

    def close(self):
        pass


def _wait_completed(client: TestClient, path: str, headers: dict) -> dict:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        st = client.get(path, headers=headers)
        assert st.status_code == 200
        body = st.json()
        if body['status'] in ('completed', 'failed', 'cancelled'):
            return body
        time.sleep(0.02)
    raise AssertionError('job timed out')


def _parse_csv(raw: bytes) -> list[list[str]]:
    assert raw.startswith(b'\xef\xbb\xbf'), 'expected UTF-8 BOM for Excel compatibility'
    text = raw.decode('utf-8-sig')
    return list(csv.reader(io.StringIO(text)))


def test_csv_export_match_and_screen_jobs_with_isolation_and_auth(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'csv-secret')
    monkeypatch.setattr(api, 'configured_backend', lambda: _StubBackend(0.88))
    headers = {'Authorization': 'Bearer csv-secret'}

    with TestClient(api.app) as client:
        # 1. Full /v1/jobs (match format) with chunked mode & evidence candidates
        match_req = {
            'documents': [{'id': 'D-1', 'text': '港口航運與防風應變測試文本' * 5}],
            'requirements': [
                {
                    'id': 'R-1',
                    'title': '港務',
                    'aspects': [{'id': 'A-1', 'focus': '港口防風', 'units': ['港務組']}],
                }
            ],
            'document_mode': 'chunked',
            'chunk_chars': 1000,
            'chunk_overlap': 100,
        }
        r = client.post('/v1/jobs', json=match_req, headers=headers)
        assert r.status_code == 202
        match_id = r.json()['job_id']
        assert _wait_completed(client, f'/v1/jobs/{match_id}', headers)['status'] == 'completed'

        # Auth check
        assert client.get(f'/v1/jobs/{match_id}/result.csv').status_code == 401
        assert client.get(f'/v1/jobs/{match_id}/result.csv', headers={'Authorization': 'Bearer wrong'}).status_code == 401

        # Cross-format isolation & unknown job
        assert client.get(f'/v1/screen/jobs/{match_id}/result.csv', headers=headers).status_code == 404
        assert client.get('/v1/jobs/does-not-exist/result.csv', headers=headers).status_code == 404

        csv_res = client.get(f'/v1/jobs/{match_id}/result.csv', headers=headers)
        assert csv_res.status_code == 200
        assert csv_res.headers['content-type'].startswith('text/csv')
        assert csv_res.headers['cache-control'] == 'no-store'
        assert csv_res.headers['x-content-type-options'] == 'nosniff'
        assert 'dme-results.csv' in csv_res.headers['content-disposition']

        rows = _parse_csv(csv_res.content)
        assert tuple(rows[0]) == CSV_HEADERS
        assert len(rows) == 2
        doc_id, req_id, asp_id, score, status, units, ev_count, ev_json = rows[1]
        assert (doc_id, req_id, asp_id, status) == ('D-1', 'R-1', 'A-1', 'relevant')
        assert float(score) == 0.88
        assert json.loads(units) == ['港務組']
        assert int(ev_count) == 1
        cands = json.loads(ev_json)
        assert len(cands) == 1 and cands[0]['char_start'] == 0

        # 2. Simplified /v1/screen/jobs (screen format)
        screen_req = {
            'documents': [{'id': 'SD-1', 'text': '簡化四欄位比對內容'}],
            'requirements': [{'id': 'SR-1', 'text': '是否提及簡化四欄位'}],
        }
        sr = client.post('/v1/screen/jobs', json=screen_req, headers=headers)
        assert sr.status_code == 202
        screen_id = sr.json()['job_id']
        assert _wait_completed(client, f'/v1/screen/jobs/{screen_id}', headers)['status'] == 'completed'
        assert client.get(f'/v1/jobs/{screen_id}/result.csv', headers=headers).status_code == 404

        scsv = client.get(f'/v1/screen/jobs/{screen_id}/result.csv', headers=headers)
        assert scsv.status_code == 200
        srows = _parse_csv(scsv.content)
        assert tuple(srows[0]) == CSV_HEADERS
        assert len(srows) == 2
        assert srows[1][0:3] == ['SD-1', 'SR-1', 'overall']
        assert srows[1][4:7] == ['relevant', '[]', '0']
        assert srows[1][7] == ''


def test_csv_export_formula_neutralization_control_chars_and_no_openpyxl(monkeypatch):
    # Verify CSV export works even without optional openpyxl installed,
    # neutralizes spreadsheet formulas (including leading whitespace), and
    # succeeds where Excel rejects illegal XML control chars (\x0c) or >32767 chars.
    monkeypatch.setitem(sys.modules, 'openpyxl', None)
    monkeypatch.setenv('DME_API_KEY', 'csv-secret')
    monkeypatch.setattr(api, 'configured_backend', lambda: _StubBackend(0.92))
    headers = {'Authorization': 'Bearer csv-secret'}

    with TestClient(api.app) as client:
        req = {
            'documents': [{'id': '=HYPERLINK("http://evil")', 'text': '頁首\x0c頁尾'}],
            'requirements': [
                {
                    'id': ' +SUM(A1)',
                    'title': '標題',
                    'aspects': [{'id': '@CMD', 'focus': '測試', 'units': ['-unit']}],
                }
            ],
            'document_mode': 'chunked',
            'chunk_chars': 1000,
            'chunk_overlap': 100,
        }
        r = client.post('/v1/jobs', json=req, headers=headers)
        assert r.status_code == 202
        jid = r.json()['job_id']
        assert _wait_completed(client, f'/v1/jobs/{jid}', headers)['status'] == 'completed'

        csv_res = client.get(f'/v1/jobs/{jid}/result.csv', headers=headers)
        assert csv_res.status_code == 200
        rows = _parse_csv(csv_res.content)
        assert rows[1][0] == '\'=HYPERLINK("http://evil")'
        assert rows[1][1] == "' +SUM(A1)"
        assert rows[1][2] == "'@CMD"
        assert json.loads(rows[1][7])[0]['text'] == '頁首\x0c頁尾'


def test_csv_export_incomplete_job_returns_409(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'csv-secret')
    monkeypatch.setattr(api, 'configured_backend', lambda: _StubBackend(0.9))
    headers = {'Authorization': 'Bearer csv-secret'}

    with TestClient(api.app) as client:
        # Simulate a running/cancelled job with no completed result
        req = {
            'documents': [{'id': 'D1', 'text': '測試'}],
            'requirements': [{'id': 'R1', 'text': '測試要項'}],
        }
        r = client.post('/v1/screen/jobs', json=req, headers=headers)
        jid = r.json()['job_id']
        _wait_completed(client, f'/v1/screen/jobs/{jid}', headers)
        # Force non-completed state on retained job to exercise 409 deterministically
        with api.app.state.jobs.lock:
            api.app.state.jobs.jobs[jid].status = 'cancelled'
            api.app.state.jobs.jobs[jid].result = None
        res = client.get(f'/v1/screen/jobs/{jid}/result.csv', headers=headers)
        assert res.status_code == 409


def test_results_csv_bytes_rejects_invalid_payload():
    try:
        results_csv_bytes({'unexpected': []})
        raise AssertionError('expected ValueError')
    except ValueError:
        pass
