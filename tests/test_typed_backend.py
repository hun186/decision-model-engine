import json
import httpx
import pytest

from dme.core import SystemOneBackend
from dme.evidence_probe import build_probe, decode_probe

def test_mixed_systemone_contract():
    probe = build_probe("發電。供水。", "是否涉及發電？")
    def respond(request):
        body = json.loads(request.content)
        assert request.url.path == "/v1/systemone"
        assert body["state"] == probe.state
        assert body["questions"] == probe.questions
        return httpx.Response(200, json={"answers": {
            "overall": {"type": "noul", "noul": .94},
            "evidence": {"type": "choice", "choice": "p01",
                         "probabilities": {"p01": .94, "p02": .03, "none": .03},
                         "confidence": .8}}})
    backend = SystemOneBackend("http://127.0.0.1:11434", model="kev:9b-bf16",
                               transport=httpx.MockTransport(respond))
    try:
        result = decode_probe(probe, backend.predict_typed(probe.state, probe.questions))
        assert result["evidence_candidates"][0]["text"] == "發電。"
    finally:
        backend.close()

def test_truncated_response_rejected():
    backend = SystemOneBackend("http://127.0.0.1:11434",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"truncated": True})))
    try:
        with pytest.raises(ValueError, match="truncated"):
            backend.predict_typed("test", {"q": {"type": "noul"}})
    finally:
        backend.close()
