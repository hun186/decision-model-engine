"""Process-local leaf admission for the API and its job worker."""
from dataclasses import dataclass
from threading import BoundedSemaphore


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
        self._slots = BoundedSemaphore(min(policy.execution_budget_capacity, policy.endpoint_capacity))
        self.name = backend.name
        self.model = getattr(backend, "model", None)
        self.max_questions = backend.max_questions
        self.supports_parallel_documents = getattr(backend, "supports_parallel_documents", False)

    def _call(self, method, state, questions):
        if not self._slots.acquire(timeout=120):
            raise TimeoutError("process-local backend admission timed out")
        try:
            return method(state, questions)
        finally:
            self._slots.release()

    def predict(self, state, questions):
        return self._call(self._backend.predict, state, questions)

    def predict_typed(self, state, questions):
        return self._call(self._backend.predict_typed, state, questions)

    def close(self):
        self._backend.close()
