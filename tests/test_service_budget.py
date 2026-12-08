import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock, Barrier

import pytest

from dme.core import MatchRequest
from dme.jobs import Jobs
from dme.service_budget import BudgetedBackend, ServicePolicy


def request():
    return MatchRequest.model_validate({
        "documents": [{"id": str(i), "text": str(i)} for i in range(4)],
        "requirements": [{"id": "r", "title": "test",
                          "aspects": [{"id": "a", "focus": "a"}]}]})


class Backend:
    name = "fake"
    max_questions = 100
    supports_parallel_documents = True

    def predict(self, state, questions):
        return dict.fromkeys(questions, .95)


def test_width_and_request_default():
    policy = ServicePolicy(4, 5, 4, 2)
    assert policy.effective_width == 2
    assert policy.prepare(request(), Backend()).question_batch == 5
    explicit = MatchRequest.model_validate({**request().model_dump(), "question_batch": 7})
    assert policy.prepare(explicit, Backend()).question_batch == 7


def test_shared_leaf_bound_and_release():
    entered = Event()
    release = Event()
    lock = Lock()
    active = peak = 0
    class Slow(Backend):
        def predict(self, state, questions):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
                if active == 2:
                    entered.set()
            try:
                assert release.wait(5)
                if state == "bad":
                    raise RuntimeError("synthetic")
                return super().predict(state, questions)
            finally:
                with lock:
                    active -= 1
    backend = BudgetedBackend(Slow(), ServicePolicy(4, 5, 4, 2))
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(backend.predict, s, {"q": {}}) for s in ["bad", "a", "b", "c"]]
        try:
            assert entered.wait(3)
        finally:
            release.set()
        with pytest.raises(RuntimeError, match="synthetic"):
            futures[0].result()
        assert all(f.result() == {"q": .95} for f in futures[1:])
    assert peak == 2 and active == 0
    assert backend.predict("ok", {"q": {}}) == {"q": .95}


def test_jobs_parallel_progress_and_cancel_group():
    barrier = Barrier(2, timeout=3)
    entered = Event()
    release = Event()
    seen = []
    lock = Lock()
    class Slow(Backend):
        def predict(self, state, questions):
            with lock:
                seen.append(state)
            barrier.wait()
            entered.set()
            assert release.wait(5)
            return super().predict(state, questions)
    policy = ServicePolicy(4, 5, 4, 2)
    jobs = Jobs(BudgetedBackend(Slow(), policy), Lock(), policy=policy)
    try:
        key = jobs.submit(request())["job_id"]
        assert entered.wait(3)
        jobs.cancel_job(key)
        release.set()
        until = time.monotonic() + 3
        while time.monotonic() < until and jobs.status(key)["status"] not in {"cancelled", "failed", "completed"}:
            time.sleep(.01)
        assert jobs.status(key)["status"] == "cancelled"
        assert sorted(seen) == ["0", "1"]
        with pytest.raises(RuntimeError):
            jobs.result(key)
    finally:
        release.set()
        jobs.close()


def test_api_uses_profile_policy(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from dme.api import app
    from pathlib import Path
    from dme.core import configured_backend
    text = (Path(__file__).resolve().parents[1] / "config/model-profiles.example.yaml").read_text()
    text = text.replace("question_batch: 10", "question_batch: 5")
    path = tmp_path / "profile.yaml"
    path.write_text(text)
    monkeypatch.setenv("DME_CONFIG", str(path))
    monkeypatch.setenv("DME_API_KEY", "test")
    monkeypatch.setenv("DME_BACKEND", "kev")
    with TestClient(app) as client:
        original = app.state.backend
        app.state.backend = Backend()
        try:
            body = request().model_dump(exclude_unset=True)
            result = client.post("/v1/matches", json=body, headers={"Authorization": "Bearer test"})
            assert result.status_code == 200
            assert result.json()["question_batch"] == 5
        finally:
            app.state.backend = original
