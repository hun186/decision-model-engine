import json
import httpx
import pytest

from dme.core import MatchRequest
from dme.generative import ChatDecisionBackend
from dme.generative_benchmark import run


def request(**opts):
    return MatchRequest.model_validate({
        "documents":[{"id":"d","text":"甲。"*750}],
        "requirements":[{"id":"r","title":"t","aspects":[{"id":"a","focus":"f"}]},
                        {"id":"s","title":"t","aspects":[{"id":"a","focus":"g"}]}],
        "document_mode":"chunked","chunk_chars":1000,"chunk_overlap":100,
        "question_batch":20,"evidence_mode":"shadow_audit",**opts})


def test_reuses_windows_and_returns_no_fake_probability():
    seen=[]
    def handler(req):
        data=json.loads(req.content)
        assert req.url.path=="/inference/v1/chat/completions"
        assert data["reasoning_effort"]=="none"
        assert data["response_format"]=={"type":"json_object"}
        seen.append(data)
        return httpx.Response(200,json={"model":"test","choices":[{"finish_reason":"stop",
            "message":{"content":'{"q0000":true,"q0001":false}'}}],
            "usage":{"prompt_tokens":120,"completion_tokens":48,"total_tokens":168}})
    b=ChatDecisionBackend("http://127.0.0.1:10100/inference/v1","test",transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(ValueError,match="baseline_only"):
            run(request(),b)
        assert not seen
        r=run(request(),b,baseline_only=True)
        assert r["requests"]==2 and r["evaluated_window_pairs"]==4
        assert r["pairs"]==2 and r["evidence_mode"]=="off"
        assert r["requested_evidence_mode"]=="shadow_audit"
        assert r["model_usage"]["completion_tokens"]==96
        rows=r["results"][0]["decisions"]
        assert [d["status"] for d in rows]==["relevant","uncertain"]
        assert all(d["score"] is None for d in rows)
        assert r["results"][0]["matched_requirements"]==["r"]
    finally:
        b.close()


@pytest.mark.parametrize("content,finish,model",[
    ('{"q0000":true,"q0000":false}',"stop","test"),
    ('{"q0000":1}',"stop","test"),
    ('{"extra":true}',"stop","test"),
    ('{"q0000":true}',"length","test"),
    ('{"q0000":true}',"stop","other"),
])
def test_bad_completion_is_rejected(content,finish,model):
    b=ChatDecisionBackend("http://127.0.0.1:10100/inference/v1","test",
        transport=httpx.MockTransport(lambda req:httpx.Response(200,json={"model":model,
            "choices":[{"finish_reason":finish,"message":{"content":content}}]})))
    try:
        with pytest.raises(ValueError):
            b.decide("test",{"q0000":{"instructions":"test"}})
    finally:
        b.close()


def test_remote_backend_rejected():
    with pytest.raises(ValueError):
        ChatDecisionBackend("https://example.com/v1","test")
