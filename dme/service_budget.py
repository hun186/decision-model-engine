"""Process-local leaf admission for the API and its job worker."""
from dataclasses import dataclass
from threading import BoundedSemaphore, Lock
from time import monotonic


@dataclass(frozen=True)
class ServicePolicy:
    document_concurrency: int = 1
    question_batch: int = 10
    execution_budget_capacity: int = 1
    endpoint_capacity: int = 1

    def __post_init__(self):
        for value, limit in ((self.document_concurrency, 16), (self.question_batch, 100),
                             (self.execution_budget_capacity, 16), (self.endpoint_capacity, 16)):
            if type(value) is not int or not 1 <= value <= limit:
                raise ValueError("invalid service policy")
        if self.document_concurrency > self.execution_budget_capacity:
            raise ValueError("document width exceeds execution budget")

    @property
    def effective_width(self):
        return min(self.document_concurrency, self.execution_budget_capacity,
                   self.endpoint_capacity)

    def prepare(self, req, backend):
        # Explicit request values override the YAML default, not the backend cap.
        batch = req.question_batch if "question_batch" in req.model_fields_set else self.question_batch
        if batch > backend.max_questions:
            raise ValueError("question batch exceeds backend limit")
        return req.model_copy(update={"question_batch": batch})


class BudgetedBackend:
    """One shared limiter at the actual backend call boundary.

    This wrapper owns no additional clients and never retries. Admission is
    process-local; a timed-out HTTP call may still be running at the provider.
    """
    def __init__(self, backend, policy: ServicePolicy):
        if policy.effective_width > 1 and getattr(backend, "supports_parallel_documents", False) is not True:
            raise ValueError("backend parallel calls not enabled")
        self._backend = backend
        self._capacity = min(policy.execution_budget_capacity, policy.endpoint_capacity)
        self._slots = BoundedSemaphore(self._capacity)
        self._metrics_lock = Lock()
        self._active = self._waiting = self._completed = self._failed = self._admission_failed = 0
        self._elapsed = 0.0
        self.name = backend.name
        self.model = getattr(backend, "model", None)
        self.max_questions = backend.max_questions
        self.supports_parallel_documents = getattr(backend, "supports_parallel_documents", False)

    def _call(self, method, state, questions):
        with self._metrics_lock:
            self._waiting += 1
        acquired = False
        try:
            acquired = self._slots.acquire(timeout=120)
        finally:
            with self._metrics_lock:
                self._waiting -= 1
                if acquired:
                    self._active += 1
                else:
                    self._admission_failed += 1
        if not acquired:
            raise TimeoutError("process-local backend admission timed out")
        started = monotonic()
        ok = False
        try:
            result = method(state, questions)
            ok = True
            return result
        finally:
            with self._metrics_lock:
                self._active -= 1
                self._completed += int(ok)
                self._failed += int(not ok)
                self._elapsed += monotonic()-started
            self._slots.release()

    def runtime_snapshot(self):
        """Local observations only; never contacts the backend."""
        with self._metrics_lock:
            count = self._completed + self._failed
            result = {"capacity": self._capacity, "active": self._active,
                      "waiting": self._waiting, "completed": self._completed,
                      "failed": self._failed, "admission_failed": self._admission_failed,
                      "mean_call_seconds": self._elapsed/count if count else None}
        from .endpoint_pool import EndpointPool
        result["endpoints"] = self._backend.snapshot() if isinstance(self._backend, EndpointPool) else None
        return result

    def predict(self, state, questions):
        return self._call(self._backend.predict, state, questions)

    def predict_typed(self, state, questions):
        return self._call(self._backend.predict_typed, state, questions)

    def close(self):
        self._backend.close()
