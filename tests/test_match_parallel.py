from threading import Barrier, Lock

import pytest

from dme.core import MatchRequest, match


def request():
    return MatchRequest.model_validate({
        "documents": [{"id": f"d{i}", "text": f"document {i}"} for i in range(4)],
        "requirements": [{"id": "r", "title": "energy",
                          "aspects": [{"id": "a", "focus": "energy"}, {"id": "b", "focus": "power"}]}],
        "question_batch": 1})


class Backend:
    name = "synthetic"
    max_questions = 100
    supports_parallel_documents = True

    def __init__(self, parallel=False):
        self.barrier = Barrier(2, timeout=5) if parallel else None
        self.lock = Lock()
        self.active = self.peak = 0

    def predict(self, state, questions):
        with self.lock:
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            if self.barrier is not None and state in ("document 0", "document 1"):
                self.barrier.wait()
            return {key: .95 if state.endswith(("0", "2")) else .05 for key in questions}
        finally:
            with self.lock:
                self.active -= 1


def test_parallel_matches_serial_and_bounds_requests():
    serial = match(request(), Backend(), collect_document_timing=True)
    backend = Backend(parallel=True)
    parallel = match(request(), backend, document_concurrency=2)
    assert parallel["results"] == serial["results"]
    assert parallel["requests"] == serial["requests"] == 8
    assert parallel["pairs"] == serial["pairs"] == 8
    assert parallel["evaluated_window_pairs"] == serial["evaluated_window_pairs"]
    assert backend.peak == 2
    assert backend.active == 0
    assert len(parallel["document_service_seconds"]) == 4
    assert len(serial["document_service_seconds"]) == 4


def test_explicit_parallel_capability_required():
    backend = Backend()
    backend.supports_parallel_documents = False
    with pytest.raises(ValueError, match="not enabled"):
        match(request(), backend, document_concurrency=2)


@pytest.mark.parametrize("width", [0, 17, True, "2"])
def test_invalid_width(width):
    with pytest.raises(ValueError, match="invalid document concurrency"):
        match(request(), Backend(), document_concurrency=width)


def test_serial_response_unchanged():
    result = match(request(), Backend())
    assert "document_concurrency" not in result
    assert "document_service_seconds" not in result
