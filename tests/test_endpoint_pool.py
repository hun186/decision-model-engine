import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock

import pytest
from dme.endpoint_pool import EndpointPool
from dme.core import configured_backend
from dme.model_profiles import ModelProfile


class Client:
    name = "kev-systemone"
    model = "kev:9b-bf16"
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, index):
        self.index = index
        self.closed = False

    def predict(self, state, questions):
        if state == "fail":
            raise RuntimeError("synthetic")
        return {k: self.index / 10 for k in questions}

    def predict_typed(self, state, questions):
        return {"index": self.index}

    def close(self):
        self.closed = True


def test_rotates_ties_and_releases_on_failure():
    clients = [Client(1), Client(2)]
    pool = EndpointPool(clients, per_endpoint=1, total=2)
    try:
        assert pool.predict("x", {"q": {}}) == {"q": .1}
        assert pool.predict_typed("x", {}) == {"index": 2}
        with pytest.raises(RuntimeError):
            pool.predict("fail", {})
        assert pool.predict("x", {"q": {}}) == {"q": .2}
        rows = pool.snapshot()
        assert [r["completed"] for r in rows] == [1, 2]
        assert [r["failed"] for r in rows] == [1, 0]
        assert all(r["active"] == 0 for r in rows)
    finally:
        pool.close()
    assert all(c.closed for c in clients)


def test_per_endpoint_and_total_cap():
    gate, entered = Event(), Event()
    lock = Lock()
    active = [0, 0]
    peaks = [0, 0]
    class Slow(Client):
        def predict(self, state, questions):
            i = self.index-1
            with lock:
                active[i] += 1
                peaks[i] = max(peaks[i], active[i])
                if sum(active) == 2:
                    entered.set()
            try:
                assert gate.wait(5)
                return super().predict(state, questions)
            finally:
                with lock:
                    active[i] -= 1
    pool = EndpointPool([Slow(1), Slow(2)], per_endpoint=1, total=2)
    try:
        with ThreadPoolExecutor(max_workers=4) as workers:
            futures = [workers.submit(pool.predict, "x", {"q": {}}) for _ in range(4)]
            try:
                assert entered.wait(3)
                assert [r["active"] for r in pool.snapshot()] == [1, 1]
            finally:
                gate.set()
            for f in futures:
                f.result()
        assert peaks == [1, 1]
    finally:
        gate.set()
        pool.close()


def test_total_cap_and_timeout():
    gate, entered = Event(), Event()
    class Slow(Client):
        def predict(self, state, questions):
            entered.set()
            assert gate.wait(5)
            return {}
    pool = EndpointPool([Slow(1), Slow(2)], per_endpoint=2, total=1, timeout=.05)
    try:
        with ThreadPoolExecutor(max_workers=1) as workers:
            f = workers.submit(pool.predict, "x", {})
            try:
                assert entered.wait(3)
                with pytest.raises(TimeoutError):
                    pool.predict("y", {})
            finally:
                gate.set()
            f.result()
    finally:
        gate.set()
        pool.close()


@pytest.mark.parametrize("url", ["http://192.0.2.1:11434", "http://127.0.0.1:11434/other"])
def test_rejects_remote_http_and_duplicate_origin(url):
    with pytest.raises(ValueError):
        ModelProfile(provider="kev", base_url="http://127.0.0.1:11434",
                     additional_base_urls=[url], model_name="test", max_questions=100)


def test_yaml_pool_and_explicit_override(monkeypatch, tmp_path):
    example = Path(__file__).resolve().parents[1] / "config/model-profiles.example.yaml"
    source = example.read_text(encoding="utf-8").replace(
        "  kev-bf16:\n", "  kev-bf16:\n    additional_base_urls: [https://example.invalid:11434]\n")
    source = source.replace("document_concurrency: 1", "document_concurrency: 2").replace(
        "execution_budget_capacity: 1", "execution_budget_capacity: 2")
    path = tmp_path / "profile.yaml"
    path.write_text(source, encoding="utf-8")
    monkeypatch.setenv("DME_CONFIG", str(path))
    for key in ("KEV_URL", "KEV_MODEL"):
        monkeypatch.delenv(key, raising=False)
    pool = configured_backend("kev")
    try:
        assert isinstance(pool, EndpointPool)
        assert pool.service_policy.effective_width == 2
        assert len(pool.snapshot()) == 2
    finally:
        pool.close()
    monkeypatch.setenv("KEV_MODEL", "other")
    with pytest.raises(ValueError, match="invalid DME model profile configuration"):
        configured_backend("kev")
    monkeypatch.setenv("KEV_URL", "http://127.0.0.1:11434")
    backend = configured_backend("kev")
    try:
        assert backend.service_policy.effective_width == 1
        assert backend.model == "other"
    finally:
        backend.close()
