import time
from threading import Event
import pytest
from fastapi.testclient import TestClient
from dme.api import app
from dme.core import (
    AsyncMatchRequest,
    MAX_ASYNC_DOCUMENTS,
    MAX_SYNC_DOCUMENTS,
    MatchRequest,
    RAW_FOCUS,
    Requirement,
    WHOLE_DOC_MAX_CHARS,
    match,
)
from dme.service_budget import ServicePolicy


class KeywordStub:
    name = 'test-double'
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, *, max_questions=100, delay=0.0):
        self.max_questions = max_questions
        self.delay = delay
        self.seen_batches = []

    def predict(self, state, questions):
        if self.delay:
            time.sleep(self.delay)
        self.seen_batches.append(len(questions))
        return {
            qid: (0.95 if '命中關鍵訊號' in state else 0.05)
            for qid in questions
        }


def await_terminal(client, path, headers):
    end = time.monotonic() + 5
    while time.monotonic() < end:
        r = client.get(path, headers=headers)
        assert r.status_code == 200
        body = r.json()
        if body['status'] in ('completed', 'failed', 'cancelled'):
            return body
        time.sleep(0.01)
    pytest.fail('job did not reach terminal state')


def test_requirement_text_shorthand_validation():
    req = MatchRequest.model_validate({
        'documents': [{'id': 'd1', 'text': '命中關鍵訊號'}],
        'requirements': [{'id': 'r1', 'text': '追蹤關鍵訊號動向', 'reference_date': '2026-12-13'}],
    })
    r = req.requirements[0]
    assert r.id == 'r1' and r.title == 'r1'
    assert r.raw_text == '追蹤關鍵訊號動向'
    assert r.aspects[0].id == 'overall' and r.aspects[0].focus == RAW_FOCUS
    assert r.reference_date.isoformat() == '2026-12-13'

    out = match(req, KeywordStub())
    dec = out['results'][0]['decisions'][0]
    assert dec['status'] == 'relevant' and dec['requirement_mode'] == 'raw_direct'
    assert dec['routing_status'] == 'not_compiled' and dec['units'] == []

    # Reject conflicting fields or blank text.
    with pytest.raises(ValueError):
        Requirement.model_validate({'id': 'r1', 'text': '內容', 'aspects': [{'id': 'a', 'focus': 'x'}]})
    with pytest.raises(ValueError):
        Requirement.model_validate({'id': 'r1', 'text': '內容', 'background': '背景'})
    with pytest.raises(ValueError):
        Requirement.model_validate({'id': 'r1', 'text': '內容', 'raw_text': '重複'})
    with pytest.raises(ValueError):
        Requirement.model_validate({'id': 'r1', 'text': '   '})


def test_auto_chunking_mixed_short_and_long_documents():
    short_text = '一般短文本不含訊號'
    long_text = ('甲' * 15000) + '命中關鍵訊號' + ('乙' * 15000)
    assert len(short_text) <= WHOLE_DOC_MAX_CHARS < len(long_text)

    req = MatchRequest.model_validate({
        'documents': [
            {'id': 'short', 'text': short_text},
            {'id': 'long', 'text': long_text},
        ],
        'requirements': [{'id': 'r1', 'text': '追蹤關鍵訊號'}],
        'document_mode': 'auto',
        'chunk_chars': 4000,
        'chunk_overlap': 400,
    })
    out = match(req, KeywordStub())
    assert out['document_mode'] == 'auto'
    short_res, long_res = out['results']

    # Short doc stays single-window whole -> can classify not_relevant cleanly.
    assert short_res['chunked'] is False and short_res['window_count'] == 1
    assert short_res['decisions'][0]['status'] == 'not_relevant'
    assert 'evidence_candidates' not in short_res['decisions'][0]

    # Long doc auto-chunks and surfaces matching window excerpt.
    assert long_res['chunked'] is True and long_res['window_count'] > 1
    long_dec = long_res['decisions'][0]
    assert long_dec['status'] == 'relevant'
    assert long_dec['score_aggregation'] == 'max_window'
    assert long_dec['evidence_candidates']
    for cand in long_dec['evidence_candidates']:
        assert cand['text'] == long_text[cand['char_start']:cand['char_end']]
        assert '命中關鍵訊號' in cand['text']

    # Existing whole mode still strictly rejects >24000 chars.
    with pytest.raises(ValueError):
        MatchRequest.model_validate({
            'documents': [{'id': 'long', 'text': long_text}],
            'requirements': [{'id': 'r1', 'text': '追蹤關鍵訊號'}],
            'document_mode': 'whole',
        })


def test_screen_sync_endpoint_contract_and_policy(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    auth = {'Authorization': 'Bearer test-secret'}

    with TestClient(app) as c:
        stub = KeywordStub()
        app.state.backend = stub
        app.state.policy = ServicePolicy(document_concurrency=1, question_batch=3, execution_budget_capacity=1, endpoint_capacity=1)

        long_text = ('甲' * 15000) + '命中關鍵訊號' + ('乙' * 15000)
        body = {
            'documents': [
                {'id': 'DOC-1', 'text': '一般短文'},
                {'id': 'DOC-2', 'text': long_text},
            ],
            'requirements': [
                {'id': 'REQ-1', 'text': '追蹤關鍵訊號', 'reference_date': '2026-12-13'},
                {'id': 'REQ-2', 'text': '第二項比對內容'},
                {'id': 'REQ-3', 'text': '第三項比對內容'},
                {'id': 'REQ-4', 'text': '第四項比對內容'},
            ],
        }
        assert c.post('/v1/screen', json=body).status_code == 401
        r = c.post('/v1/screen', json=body, headers=auth)
        assert r.status_code == 200
        out = r.json()
        assert out['document_mode'] == 'auto'
        assert out['pairs'] == 8
        assert len(out['matches']) == 8
        # YAML ServicePolicy default question_batch=3 respected when omitted (4 questions -> 3 + 1).
        assert max(stub.seen_batches) == 3

        by_pair = {(m['document_id'], m['requirement_id']): m for m in out['matches']}
        assert by_pair[('DOC-1', 'REQ-1')]['status'] == 'not_relevant'
        assert by_pair[('DOC-1', 'REQ-1')]['chunked'] is False
        assert by_pair[('DOC-1', 'REQ-1')]['evidence_candidates'] == []
        assert by_pair[('DOC-1', 'REQ-1')]['reference_date'] == '2026-12-13'
        assert by_pair[('DOC-2', 'REQ-1')]['status'] == 'relevant'
        assert by_pair[('DOC-2', 'REQ-1')]['chunked'] is True
        assert by_pair[('DOC-2', 'REQ-1')]['window_count'] > 1
        assert len(by_pair[('DOC-2', 'REQ-1')]['evidence_candidates']) >= 1

        # Reject unexpected typo fields cleanly (extra='forbid').
        bad_typo = {
            'documents': [{'id': 'DOC-1', 'content': '打錯欄位名'}],
            'requirements': [{'id': 'REQ-1', 'text': '要項'}],
        }
        assert c.post('/v1/screen', json=bad_typo, headers=auth).status_code == 422

        # Reject question_batch exceeding backend limit.
        stub.max_questions = 2
        assert c.post('/v1/screen', json={**body, 'question_batch': 3}, headers=auth).status_code == 422
        stub.max_questions = 100

        # Backend failure returns 502 with no partial results.
        class Broken(KeywordStub):
            def predict(self, state, questions):
                raise RuntimeError('secret internal error')
        app.state.backend = Broken()
        fail_r = c.post('/v1/screen', json=body, headers=auth)
        assert fail_r.status_code == 502 and 'secret internal error' not in fail_r.text


def test_large_batch_async_screen_and_match_jobs(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    auth = {'Authorization': 'Bearer test-secret'}

    # 120 docs exceeds sync cap (100) but succeeds on async endpoints (cap 1000).
    docs_120 = [{'id': f'DOC-{i:03d}', 'text': ('命中關鍵訊號' if i % 2 == 0 else '一般內容')} for i in range(120)]
    reqs_simple = [{'id': 'REQ-1', 'text': '追蹤關鍵訊號'}]

    with TestClient(app) as c:
        stub = KeywordStub()
        app.state.backend = stub
        app.state.jobs.backend = stub

        # Sync endpoints reject >100 documents.
        assert c.post('/v1/screen', json={'documents': docs_120, 'requirements': reqs_simple}, headers=auth).status_code == 422
        assert c.post('/v1/matches', json={'documents': docs_120, 'requirements': reqs_simple}, headers=auth).status_code == 422

        # Async /v1/screen/jobs accepts 120 docs and returns flat matches.
        assert c.post('/v1/screen/jobs', json={'documents': docs_120, 'requirements': reqs_simple}).status_code == 401
        sub = c.post('/v1/screen/jobs', json={'documents': docs_120, 'requirements': reqs_simple}, headers=auth)
        assert sub.status_code == 202
        job_id = sub.json()['job_id']
        assert sub.json()['total_documents'] == 120
        assert sub.json()['result_format'] == 'screen'

        # Format isolation: screen job is not exposed on /v1/jobs/{job_id}.
        assert c.get(f'/v1/jobs/{job_id}', headers=auth).status_code == 404
        assert c.get(f'/v1/jobs/{job_id}/result', headers=auth).status_code == 404

        done = await_terminal(c, f'/v1/screen/jobs/{job_id}', auth)
        assert done['status'] == 'completed'
        assert done['processed_documents'] == 120
        assert done['progress_percent'] == 100.0
        res = c.get(f'/v1/screen/jobs/{job_id}/result', headers=auth)
        assert res.status_code == 200
        payload = res.json()
        assert payload['pairs'] == 120 and len(payload['matches']) == 120
        assert payload['matches'][0]['status'] == 'relevant'
        assert payload['matches'][1]['status'] == 'not_relevant'

        # Async /v1/jobs also accepts 120 docs with shorthand requirement & document_mode='auto'.
        sub2 = c.post('/v1/jobs', json={'documents': docs_120, 'requirements': reqs_simple, 'document_mode': 'auto'}, headers=auth)
        assert sub2.status_code == 202
        job2 = sub2.json()['job_id']
        assert c.get(f'/v1/screen/jobs/{job2}', headers=auth).status_code == 404
        done2 = await_terminal(c, f'/v1/jobs/{job2}', auth)
        assert done2['status'] == 'completed' and done2['progress_percent'] == 100.0
        res2 = c.get(f'/v1/jobs/{job2}/result', headers=auth)
        assert res2.status_code == 200 and res2.json()['pairs'] == 120


def test_screen_job_cancel_and_async_bounds(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    auth = {'Authorization': 'Bearer test-secret'}

    entered = Event()
    release = Event()

    class SlowStub(KeywordStub):
        def predict(self, state, questions):
            entered.set()
            release.wait(2)
            return super().predict(state, questions)

    with TestClient(app) as c:
        slow = SlowStub()
        app.state.backend = slow
        app.state.jobs.backend = slow
        body = {
            'documents': [{'id': f'D{i}', 'text': '內容'} for i in range(4)],
            'requirements': [{'id': 'R1', 'text': '要項'}],
        }
        try:
            job_id = c.post('/v1/screen/jobs', json=body, headers=auth).json()['job_id']
            assert entered.wait(2)
            assert c.get(f'/v1/screen/jobs/{job_id}/result', headers=auth).status_code == 409
            cancel = c.post(f'/v1/screen/jobs/{job_id}/cancel', headers=auth)
            assert cancel.status_code == 202 and cancel.json()['cancellation_requested'] is True
            release.set()
            done = await_terminal(c, f'/v1/screen/jobs/{job_id}', auth)
            assert done['status'] == 'cancelled'
            assert c.get(f'/v1/screen/jobs/{job_id}/result', headers=auth).status_code == 409
        finally:
            release.set()

    # Bound checks: > MAX_ASYNC_DOCUMENTS rejected.
    with pytest.raises(ValueError):
        AsyncMatchRequest.model_validate({
            'documents': [{'id': f'D{i}', 'text': 'x'} for i in range(MAX_ASYNC_DOCUMENTS + 1)],
            'requirements': [{'id': 'R1', 'text': 'y'}],
        })
    # Bound checks: single document > 10000 window*aspect pairs rejected even on async.
    with pytest.raises(ValueError):
        AsyncMatchRequest.model_validate({
            'documents': [{'id': 'D1', 'text': '甲' * 110000}],
            'requirements': [{'id': 'R1', 'title': 't', 'aspects': [{'id': f'a{i}', 'focus': 'f'} for i in range(100)]}],
            'document_mode': 'auto',
            'chunk_chars': 1000,
            'chunk_overlap': 100,
        })
    assert MAX_SYNC_DOCUMENTS == 100 and MAX_ASYNC_DOCUMENTS == 1000


def test_auto_windowing_across_other_match_request_consumers():
    from dme.generative_benchmark import run as run_categorical
    from dme.strategy_advisory import advise_strategy
    from dme.native_matrix import fixed_probe

    long_text = ('甲乙丙丁。\n' * 5000)  # 30,000 chars > WHOLE_DOC_MAX_CHARS
    assert len(long_text) > WHOLE_DOC_MAX_CHARS

    req = MatchRequest.model_validate({
        'documents': [{'id': 'long', 'text': long_text}],
        'requirements': [{'id': 'r1', 'text': '追蹤關鍵訊號'}],
        'document_mode': 'auto',
        'chunk_chars': 4000,
        'chunk_overlap': 400,
    })

    class NegativeChatStub:
        name = 'chat-stub'
        model = 'stub'
        def decide(self, state, batch):
            assert len(state) <= 4000
            return {k: False for k in batch}, {'usage': None}

    cat = run_categorical(req, NegativeChatStub())
    assert cat['results'][0]['window_count'] > 1
    assert cat['evaluated_window_pairs'] == cat['results'][0]['window_count']
    # Multi-window all-false must classify as uncertain, matching core.match.
    assert cat['results'][0]['decisions'][0]['status'] == 'uncertain'

    adv = advise_strategy(req)
    assert adv['documents'][0]['window_count'] == cat['results'][0]['window_count']

    # fixed_probe with document_mode='auto' uses the first chunk window (<= 4000 chars), not full 30k text
    # (which would otherwise fail build_probe's 24,000-char limit).
    para = ('第一段測試內容' * 50) + '。\n'  # ~302 chars per passage -> ~13 passages per 4000-char window
    probe_req = MatchRequest.model_validate({
        'documents': [{'id': 'long', 'text': para * 100}],  # ~30,200 chars > 24,000
        'requirements': [{'id': f'r{i}', 'text': f'要項{i}'} for i in range(10)],
        'document_mode': 'auto',
        'chunk_chars': 4000,
        'chunk_overlap': 400,
    })
    state, bank = fixed_probe(probe_req)
    assert len(bank) == 100
    assert len(state) <= 25 and sum(len(v) for v in state.values()) <= 4000


def test_screen_one_and_job_listing_endpoints(monkeypatch):
    monkeypatch.setenv('DME_API_KEY', 'test-secret')
    monkeypatch.setenv('DME_BACKEND', 'kev')
    auth = {'Authorization': 'Bearer test-secret'}

    with TestClient(app) as c:
        stub = KeywordStub()
        app.state.backend = stub
        app.state.jobs.backend = stub
        app.state.policy = ServicePolicy(document_concurrency=1, question_batch=2, execution_budget_capacity=1, endpoint_capacity=1)

        # POST /v1/screen/one: auth, minimal fields, auto chunking, ServicePolicy default batch, extra='forbid'.
        one_body = {
            'document_id': 'SINGLE-1',
            'document_text': ('甲' * 15000) + '命中關鍵訊號' + ('乙' * 15000),
            'requirements': [
                {'id': 'R1', 'text': '追蹤關鍵訊號'},
                {'id': 'R2', 'text': '第二條'},
                {'id': 'R3', 'text': '第三條'},
            ],
        }
        assert c.post('/v1/screen/one', json=one_body).status_code == 401
        r = c.post('/v1/screen/one', json=one_body, headers=auth)
        assert r.status_code == 200
        out = r.json()
        assert out['pairs'] == 3 and len(out['matches']) == 3
        assert out['matches'][0]['document_id'] == 'SINGLE-1'
        assert out['matches'][0]['chunked'] is True and out['matches'][0]['status'] == 'relevant'
        # Policy default batch=2 honored when question_batch omitted (3 questions -> 2 + 1).
        assert max(stub.seen_batches) == 2

        # Reject unknown field typo.
        assert c.post('/v1/screen/one', json={**one_body, 'doc_id': 'bad'}, headers=auth).status_code == 422

        # GET /v1/screen/jobs and GET /v1/jobs: auth, no-store, newest-first order, format isolation.
        assert c.get('/v1/screen/jobs').status_code == 401
        assert c.get('/v1/jobs').status_code == 401

        s1 = c.post('/v1/screen/jobs', json={'documents': [{'id': 'D1', 'text': 'x'}], 'requirements': [{'id': 'R1', 'text': 'y'}]}, headers=auth).json()['job_id']
        m1 = c.post('/v1/jobs', json={'documents': [{'id': 'D1', 'text': 'x'}], 'requirements': [{'id': 'R1', 'text': 'y'}]}, headers=auth).json()['job_id']
        s2 = c.post('/v1/screen/jobs', json={'documents': [{'id': 'D2', 'text': 'x'}], 'requirements': [{'id': 'R1', 'text': 'y'}]}, headers=auth).json()['job_id']

        await_terminal(c, f'/v1/screen/jobs/{s1}', auth)
        await_terminal(c, f'/v1/jobs/{m1}', auth)
        await_terminal(c, f'/v1/screen/jobs/{s2}', auth)

        sl = c.get('/v1/screen/jobs', headers=auth)
        assert sl.status_code == 200 and sl.headers['cache-control'] == 'no-store'
        s_ids = [j['job_id'] for j in sl.json()['jobs']]
        assert s_ids == [s2, s1] and m1 not in s_ids

        ml = c.get('/v1/jobs', headers=auth)
        assert ml.status_code == 200 and ml.headers['cache-control'] == 'no-store'
        m_ids = [j['job_id'] for j in ml.json()['jobs']]
        assert m_ids == [m1] and s1 not in m_ids and s2 not in m_ids


