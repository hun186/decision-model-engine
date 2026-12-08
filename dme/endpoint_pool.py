"""Explicit same-model endpoint pool; client-side admission only."""
from __future__ import annotations

from threading import Condition
from time import monotonic


class EndpointPool:
    """Own clients; select least occupied eligible endpoint, rotate ties.

    No retries, remote health claims, cross-process coordination or automatic
    model substitutions. The configured model identity is an operator assertion.
    """
    supports_parallel_documents = True

    def __init__(self, clients, *, per_endpoint: int, total: int, timeout=120):
        self._clients = tuple(clients)
        if not 2 <= len(self._clients) <= 16:
            raise ValueError("pool requires 2..16 endpoints")
        first = self._clients[0]
        if any((c.name, c.model, c.max_questions) != (first.name, first.model, first.max_questions)
               or getattr(c, "supports_parallel_documents", False) is not True for c in self._clients):
            raise ValueError("pool model contract mismatch")
        if any(type(n) is not int or not 1 <= n <= 16 for n in (per_endpoint, total)):
            raise ValueError("invalid pool capacity")
        self.name, self.model, self.max_questions = first.name, first.model, first.max_questions
        self._limit = per_endpoint
        self._total = min(total, per_endpoint * len(self._clients))
        self._timeout = timeout
        self._condition = Condition()
        self._active = [0] * len(self._clients)
        self._completed = [0] * len(self._clients)
        self._failed = [0] * len(self._clients)
        self._elapsed = [0.0] * len(self._clients)
        self._next = 0
        self._closed = False

    def _acquire(self):
        deadline = monotonic() + self._timeout
        with self._condition:
            while True:
                if self._closed:
                    raise RuntimeError("endpoint pool closed")
                eligible = [i for i, n in enumerate(self._active) if n < self._limit]
                if eligible and sum(self._active) < self._total:
                    i = min(eligible, key=lambda j: (self._active[j], (j-self._next) % len(self._clients)))
                    self._active[i] += 1
                    self._next = (i+1) % len(self._clients)
                    return i
                remaining = deadline-monotonic()
                if remaining <= 0:
                    raise TimeoutError("endpoint pool admission timed out")
                self._condition.wait(remaining)

    def _call(self, method, state, questions):
        i = self._acquire()
        started = monotonic()
        ok = False
        try:
            answer = getattr(self._clients[i], method)(state, questions)
            ok = True
            return answer
        finally:
            with self._condition:
                self._active[i] -= 1
                self._completed[i] += int(ok)
                self._failed[i] += int(not ok)
                self._elapsed[i] += monotonic()-started
                self._condition.notify_all()

    def predict(self, state, questions):
        return self._call("predict", state, questions)

    def predict_typed(self, state, questions):
        return self._call("predict_typed", state, questions)

    def snapshot(self):
        """Bounded counters; no URL, document, credentials or response bodies."""
        with self._condition:
            return [{"endpoint": f"endpoint-{i+1}", "active": n,
                     "completed": self._completed[i], "failed": self._failed[i],
                     "mean_call_seconds": (self._elapsed[i]/(self._completed[i]+self._failed[i])
                                           if self._completed[i]+self._failed[i] else None)}
                    for i, n in enumerate(self._active)]

    def close(self):
        with self._condition:
            if self._closed:
                return
            self._closed = True
            self._condition.notify_all()
            while any(self._active):
                self._condition.wait()
        for client in self._clients:
            client.close()
