import json
from threading import Event
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from dme.service_budget import BudgetedBackend, ServicePolicy


class Backend:
    name = "synthetic"
    model = "synthetic"
    max_questions = 100
    supports_parallel_documents = True
    def predict(self, state, questions):
        if state == "bad":
            raise ValueError("private-error")
        return dict.fromkeys(questions, .95)
    def predict_typed(self, state, questions):
        return self.predict(state, questions)
    def close(self):
        pass


def test_counters_and_no_private_data():
    b = BudgetedBackend(Backend(), ServicePolicy())
    assert b.runtime_snapshot()["mean_call_seconds"] is None
    b.predict("private-text", {"q": {}})
    with pytest.raises(ValueError):
        b.predict_typed("bad", {"q": {}})
    s = b.runtime_snapshot()
    assert (s["completed"], s["failed"], s["active"], s["waiting"]) == (1, 1, 0, 0)
    assert s["admission_failed"] == 0
    assert s["mean_call_seconds"] >= 0
    assert s["endpoints"] is None
    assert "private" not in json.dumps(s)


def test_active_snapshot_without_backend_call():
    entered, release = Event(), Event()
    class Slow(Backend):
        def predict(self, state, questions):
            entered.set()
            assert release.wait(3)
            return {}
    b = BudgetedBackend(Slow(), ServicePolicy())
    with ThreadPoolExecutor(max_workers=1) as executor:
        f = executor.submit(b.predict, "x", {})
        try:
            assert entered.wait(2)
            assert b.runtime_snapshot()["active"] == 1
        finally:
            release.set()
        f.result()
    assert b.runtime_snapshot()["active"] == 0


def test_runtime_route_auth_and_counts(monkeypatch):
    import dme.api as api
    monkeypatch.setenv("DME_API_KEY", "test-key")
    monkeypatch.setattr(api, "configured_backend", lambda: Backend())
    with TestClient(api.app) as client:
        assert client.get("/v1/runtime").status_code == 401
        auth = {"Authorization": "Bearer test-key"}
        r = client.get("/v1/runtime", headers=auth)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
        assert r.json()["model_readiness"] == "not_checked"
        assert r.json()["observations"]["completed"] == 0
        assert client.post("/v1/matches", headers=auth, json={
            "documents": [{"id":"d","text":"text"}],
            "requirements": [{"id":"r","title":"test","aspects":[{"id":"a","focus":"energy"}]}]
        }).status_code == 200
        s = client.get("/v1/runtime", headers=auth).json()
        assert s["observations"]["completed"] == 1
        assert s["task_busy"] is False
