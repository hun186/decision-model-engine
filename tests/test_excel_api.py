import io
import time
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
from dme.api import app
from dme.excel_api import MAX_XLSX_BYTES, XLSX_MEDIA_TYPE


class StubBackend:
    name = 'test-double'
    max_questions = 100
    supports_parallel_documents = True

    def predict(self, state, questions):
        return {qid: 0.92 for qid in questions}


def await_terminal(client, path, headers):
    end = time.monotonic() + 5
    while time.monotonic() < end:
        body = client.get(path, headers=headers).json()
        if body['status'] in ('completed', 'failed', 'cancelled'):
            return body
        time.sleep(0.01)
    pytest.fail('job did not complete')


def sample_structured_request():
    return {
        'documents': [{'id': 'DOC-1', 'text': '=SUM(1,1) 測試文本'}],
        'requirements': [{
            'id': 'REQ-1',
            'title': '示範要項',
            'background': '背景',
            'scope': '範圍',
            'aspects': [{'id': 'A1', 'focus': '測試面向', 'units': ['甲組']}],
        }],
    }


def test_excel_template_import_and_formula_safety(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    auth = {'Authorization': 'Bearer test-secret'}

    with TestClient(app) as c:
        req = sample_structured_request()
        assert c.post('/v1/excel/template', json=req).status_code == 401
        tpl = c.post('/v1/excel/template', json=req, headers=auth)
        assert tpl.status_code == 200
        assert tpl.headers['content-type'] == XLSX_MEDIA_TYPE
        assert tpl.headers['cache-control'] == 'no-store'

        # Verify leading '=' text was written as literal string, not formula.
        wb = load_workbook(io.BytesIO(tpl.content), data_only=False)
        assert wb['Documents']['B2'].data_type == 's'
        assert wb['Documents']['B2'].value == '=SUM(1,1) 測試文本'
        wb.close()

        # Import back via POST /v1/excel/import with document_mode=auto.
        assert c.post('/v1/excel/import', content=tpl.content).status_code == 401
        imp = c.post(
            '/v1/excel/import?document_mode=auto&question_batch=5&threshold=0.75',
            content=tpl.content,
            headers={**auth, 'Content-Type': XLSX_MEDIA_TYPE},
        )
        assert imp.status_code == 200
        parsed = imp.json()
        assert parsed['document_mode'] == 'auto'
        assert parsed['question_batch'] == 5
        assert parsed['threshold'] == 0.75
        assert parsed['documents'][0]['text'] == '=SUM(1,1) 測試文本'
        assert parsed['requirements'][0]['aspects'][0]['units'] == ['甲組']

        # Raw requirements cannot be exported to structured Excel template.
        raw_req = {
            'documents': [{'id': 'D1', 'text': 'hello'}],
            'requirements': [{'id': 'R1', 'text': '原文要項'}],
        }
        assert c.post('/v1/excel/template', json=raw_req, headers=auth).status_code == 422

        # Reject empty upload, corrupt zip, formula cells, and >5 MiB upload.
        assert c.post('/v1/excel/import', content=b'', headers=auth).status_code == 422
        assert c.post('/v1/excel/import', content=b'not-a-zip', headers=auth).status_code == 422
        assert c.post('/v1/excel/import', content=b'x' * (MAX_XLSX_BYTES + 1), headers=auth).status_code == 413

        bad_wb = Workbook()
        ws = bad_wb.active
        ws.title = 'Documents'
        ws.append(['id', 'text'])
        ws.append(['D1', '=1+1'])
        bad_wb.create_sheet('Requirements').append(['id', 'title', 'background', 'scope'])
        bad_wb.create_sheet('Aspects').append(['requirement_id', 'id', 'focus', 'units'])
        buf = io.BytesIO()
        bad_wb.save(buf)
        bad_wb.close()
        assert c.post('/v1/excel/import', content=buf.getvalue(), headers=auth).status_code == 422

        # Valid ZIP missing [Content_Types].xml or containing broken XML must return 422, not 500.
        import zipfile
        non_xlsx_zip = io.BytesIO()
        with zipfile.ZipFile(non_xlsx_zip, 'w') as zf:
            zf.writestr('foo.txt', 'hello')
        assert c.post('/v1/excel/import', content=non_xlsx_zip.getvalue(), headers=auth).status_code == 422

        broken_xml_zip = io.BytesIO()
        with zipfile.ZipFile(broken_xml_zip, 'w') as zf:
            zf.writestr('[Content_Types].xml', '<broken')
        assert c.post('/v1/excel/import', content=broken_xml_zip.getvalue(), headers=auth).status_code == 422


def test_job_and_screen_job_result_excel_export(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    auth = {'Authorization': 'Bearer test-secret'}

    with TestClient(app) as c:
        stub = StubBackend()
        app.state.backend = stub
        app.state.jobs.backend = stub

        # 1) Full /v1/jobs result.xlsx
        job_id = c.post('/v1/jobs', json=sample_structured_request(), headers=auth).json()['job_id']
        assert await_terminal(c, f'/v1/jobs/{job_id}', auth)['status'] == 'completed'
        assert c.get(f'/v1/jobs/{job_id}/result.xlsx').status_code == 401
        assert c.get(f'/v1/screen/jobs/{job_id}/result.xlsx', headers=auth).status_code == 404
        xr = c.get(f'/v1/jobs/{job_id}/result.xlsx', headers=auth)
        assert xr.status_code == 200 and xr.headers['content-type'] == XLSX_MEDIA_TYPE
        wb = load_workbook(io.BytesIO(xr.content))
        assert set(wb.sheetnames) == {'Decisions', 'CandidateEvidence', 'Metadata'}
        rows = list(wb['Decisions'].iter_rows(values_only=True))
        assert rows[1][0] == 'DOC-1' and rows[1][1] == 'REQ-1' and rows[1][4] == 'relevant'
        wb.close()

        # 2) Simplified /v1/screen/jobs result.xlsx
        screen_body = {
            'documents': [{'id': 'S-DOC', 'text': '簡化測試'}],
            'requirements': [{'id': 'S-REQ', 'text': '簡化要項'}],
        }
        sjob = c.post('/v1/screen/jobs', json=screen_body, headers=auth).json()['job_id']
        assert await_terminal(c, f'/v1/screen/jobs/{sjob}', auth)['status'] == 'completed'
        assert c.get(f'/v1/jobs/{sjob}/result.xlsx', headers=auth).status_code == 404
        sxr = c.get(f'/v1/screen/jobs/{sjob}/result.xlsx', headers=auth)
        assert sxr.status_code == 200 and sxr.headers['content-type'] == XLSX_MEDIA_TYPE
        swb = load_workbook(io.BytesIO(sxr.content))
        assert set(swb.sheetnames) == {'Decisions', 'CandidateEvidence', 'Metadata'}
        srows = list(swb['Decisions'].iter_rows(values_only=True))
        assert srows[1][0] == 'S-DOC' and srows[1][1] == 'S-REQ' and srows[1][2] == 'overall'
        swb.close()

        # 3) XML-illegal control characters (e.g. form-feed '\x0c') must return 422, not 500.
        illegal_req = sample_structured_request()
        illegal_req['documents'][0]['text'] = 'PDF copied text\x0cpage 2'
        assert c.post('/v1/excel/template', json=illegal_req, headers=auth).status_code == 422

        illegal_job = c.post(
            '/v1/jobs',
            json={**illegal_req, 'document_mode': 'chunked', 'chunk_chars': 1000, 'chunk_overlap': 100},
            headers=auth,
        ).json()['job_id']
        assert await_terminal(c, f'/v1/jobs/{illegal_job}', auth)['status'] == 'completed'
        assert c.get(f'/v1/jobs/{illegal_job}/result.xlsx', headers=auth).status_code == 422
