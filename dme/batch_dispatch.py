"""Request-local envelope dispatch, preserving actual caller-side call counts."""
from dataclasses import dataclass
from .context_budget import plan_batches, MAX_CONTEXT


class PayloadLimitError(ValueError):
    """A single question and its state cannot fit the configured envelope."""


@dataclass(frozen=True)
class PayloadEnvelope:
    payload_budget: int
    max_questions: int

    def __post_init__(self):
        if type(self.payload_budget) is not int or not 256 <= self.payload_budget <= MAX_CONTEXT:
            raise ValueError("invalid payload envelope")
        if type(self.max_questions) is not int or not 1 <= self.max_questions <= 100:
            raise ValueError("invalid question limit")


class EnvelopeBackend:
    """Request-local metadata only; never splits or retries a backend call."""
    def __init__(self, backend, payload_budget):
        self._backend = backend
        self.payload_budget_bytes = PayloadEnvelope(payload_budget, backend.max_questions).payload_budget

    def __getattr__(self, name):
        return getattr(self._backend, name)


def dispatch_batches(backend, state, questions, question_batch):
    """Return complete ordered batches before dispatch; no partial plan."""
    width = min(question_batch, backend.max_questions)
    envelope = getattr(backend, "payload_budget_bytes", None)
    if envelope is None:
        items = list(questions.items())
        return [dict(items[i:i+width]) for i in range(0,len(items),width)]
    model = getattr(backend, "model", None)
    if not isinstance(model, str) or not model:
        raise ValueError("explicit envelope requires a model identity")
    plan = plan_batches(model,state,questions,PayloadEnvelope(envelope,width))
    if plan["status"] != "planned":
        raise PayloadLimitError("question exceeds configured payload envelope")
    return [{key:questions[key] for key in row["question_ids"]} for row in plan["batches"]]
