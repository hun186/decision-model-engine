import json
import httpx
import pytest

from dme.core import SystemOneBackend
from dme.endpoint_pool import EndpointPool
from dme.ollama_capabilities import inspect_backend, inspect_endpoint

MODEL = "kev:9b-bf16"
DIGEST = "a" * 64


def client(*, identity=DIGEST, loaded=True, precision="BF16", changed=False,
           active_digest=None, missing_model=False):
    paths = []
    def handler(request):
        path = request.url.path
        paths.append(path)
        card = {"name": MODEL, "model": MODEL, "digest": identity,
                "size": 17000000000, "details": {"quantization_level": precision}}
        if path == "/api/tags":
            assert request.method == "GET"
            if missing_model:
                return httpx.Response(200, json={"models": []})
            if changed and paths.count(path) > 1:
                card["digest"] = "b" * 64
            return httpx.Response(200, json={"models": [card]})
        if path == "/api/show":
            assert request.method == "POST"
            assert json.loads(request.content) == {"model": MODEL, "verbose": False}
            return httpx.Response(200, json={
                "model_info": {"general.architecture": "testarch",
                               "testarch.context_length": 32768},
                "parameters": "num_ctx 8192\n",
                "details": {"quantization_level": precision},
                "capabilities": ["test-capability"],
                "template": "do not retain this payload"})
        if path == "/api/ps":
            assert request.method == "GET"
            card.update(context_length=4096, size_vram=10000000000)
            if active_digest is not None:
                card["digest"] = active_digest
            return httpx.Response(200, json={"models": [card] if loaded else []})
        raise AssertionError("unexpected call")
    b = SystemOneBackend("http://127.0.0.1:11434", model=MODEL,
                         transport=httpx.MockTransport(handler))
    return b, paths


def test_inspection_distinguishes_architecture_config_and_live_context():
    b, paths = client()
    try:
        r = inspect_endpoint(b, expected_precision="bf16", expected_digest=DIGEST)
        assert r["architecture_context_length"] == 32768
        assert r["declared_num_ctx"] == 8192
        assert r["loaded_context_length"] == 4096
        assert r["loaded_vram_bytes"] == 10000000000
        assert r["configured_question_limit"] == 100
        assert not r["systemone_inference_verified"]
        assert "do not retain" not in json.dumps(r)
        assert paths == ["/api/tags", "/api/show", "/api/ps", "/api/tags"]
    finally:
        b.close()


def test_unloaded_is_not_false_readiness():
    b, _ = client(loaded=False)
    try:
        r = inspect_backend(b)
        assert r["status"] == "observed"
        assert r["minimum_observed_loaded_context"] is None
        assert r["endpoints"][0]["loaded"] is False
    finally:
        b.close()


@pytest.mark.parametrize("kwargs,expected", [
    ({"changed": True}, None),
    ({"active_digest": "b"*64}, None),
    ({"missing_model": True}, None),
    ({"precision": "Q8_0"}, "bf16"),
    ({"identity": "not-a-digest"}, None),
])
def test_invalid_identity_is_blocked(kwargs, expected):
    b, _ = client(**kwargs)
    try:
        r = inspect_backend(b, expected_precision=expected)
        assert r["status"] == "blocked"
        assert not r["same_reported_digest"]
        assert r["endpoints"][0]["status"] == "blocked"
    finally:
        b.close()


@pytest.mark.parametrize("other,expected", [(DIGEST, "observed"), ("b"*64, "blocked")])
def test_pool_digest_comparison(other, expected):
    a, _ = client()
    b, _ = client(identity=other)
    p = EndpointPool([a,b], per_endpoint=1, total=2)
    try:
        r = inspect_backend(p, expected_precision="bf16")
        assert r["status"] == expected
        assert r["same_reported_digest"] == (expected == "observed")
        assert len(r["endpoints"]) == 2
    finally:
        p.close()


def test_digest_pin_mismatch_and_no_private_errors():
    b, _ = client()
    try:
        r = inspect_backend(b, expected_digest="b"*64)
        assert r["status"] == "blocked"
        assert "127.0.0.1" not in json.dumps(r)
        assert "digest mismatch" not in json.dumps(r)
    finally:
        b.close()


@pytest.mark.parametrize("requested,reported", [
    ("clef-flash", "clef-flash:latest"),
    ("registry.ollama.ai/library/kev:9b-bf16", "kev:9b-bf16"),
    ("library/kev:9b-bf16", "registry.ollama.ai/library/kev:9b-bf16"),
    ("myteam/kev", "registry.ollama.ai/myteam/kev:latest"),
    ("REGISTRY.OLLAMA.AI/Library/KEV:Latest", "kev:latest"),
])
def test_model_name_normalization(requested, reported):
    from dme.ollama_capabilities import card_for
    card = {"model": reported, "name": requested}
    assert card_for({"models": [card]}, requested) == card


def test_normalization_does_not_conflate_registry_namespace_or_tag():
    from dme.ollama_capabilities import card_for
    for other in ("other/kev:latest", "other.example/library/kev:latest", "kev:q8"):
        with pytest.raises(ValueError):
            card_for({"models": [{"name": other}]}, "kev")
    with pytest.raises(ValueError, match="ambiguous"):
        card_for({"models": [{"name": "kev"}, {"name": "kev:latest"}]}, "kev")
    with pytest.raises(ValueError, match="inconsistent"):
        card_for({"models": [{"model": "kev:latest", "name": "other/kev:latest"}]}, "kev")
