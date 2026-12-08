"""Bounded, request-local document scheduling; not yet wired into the API."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from typing import Callable, Iterable, TypeVar

T = TypeVar("T")
R = TypeVar("R")
MAX_DOCUMENT_CONCURRENCY = 16


def schedule_documents(items: Iterable[T], work: Callable[[T], R], *,
                       concurrency: int = 1) -> list[R]:
    """Keep at most concurrency calls in flight, preserving original order.

    Callers must supply a thread-safe worker for concurrency > 1. A failure
    stops new submissions, cancels queued work and drains already-running
    work before propagating the original exception. No partial list escapes.
    This is not a process-wide resource limiter or a backend cancellation API.
    """
    if (isinstance(concurrency, bool) or not isinstance(concurrency, int)
            or not 1 <= concurrency <= MAX_DOCUMENT_CONCURRENCY):
        raise ValueError("document concurrency must be an integer in 1..16")
    if concurrency == 1:
        return [work(item) for item in items]
    source = iter(enumerate(items))
    results: dict[int, R] = {}
    pending = {}
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        def fill():
            while len(pending) < concurrency:
                try:
                    index, item = next(source)
                except StopIteration:
                    break
                pending[pool.submit(work, item)] = index

        try:
            fill()
            while pending:
                done, _ = wait(pending, return_when=FIRST_COMPLETED)
                # Do not refill if any completed work in this group failed.
                for future in sorted(done, key=pending.__getitem__):
                    index = pending.pop(future)
                    results[index] = future.result()
                fill()
        except BaseException:
            for future in pending:
                future.cancel()
            raise
    return [results[i] for i in range(len(results))]
