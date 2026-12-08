from threading import Barrier, Lock

import pytest

from dme.document_scheduler import schedule_documents


def test_serial_default_preserves_order():
    seen = []
    assert schedule_documents(range(4), lambda x: seen.append(x) or x * 2) == [0, 2, 4, 6]
    assert seen == [0, 1, 2, 3]


def test_parallel_bound_and_order():
    rendezvous = Barrier(2, timeout=5)
    lock = Lock()
    active = peak = 0

    def work(x):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            if x < 2:
                rendezvous.wait()
            return x * 2
        finally:
            with lock:
                active -= 1

    assert schedule_documents(range(8), work, concurrency=2) == list(range(0, 16, 2))
    assert peak == 2
    assert active == 0


@pytest.mark.parametrize("value", [0, 17, True, 1.5, "2"])
def test_invalid_limit(value):
    with pytest.raises(ValueError):
        schedule_documents([1], lambda x: x, concurrency=value)


def test_empty_input():
    assert schedule_documents([], lambda x: x, concurrency=4) == []


def test_failure_stops_refill_and_drains():
    rendezvous = Barrier(2, timeout=5)
    # Both first tasks fail, so no successful first completion can refill.
    seen = []
    lock = Lock()

    def work(x):
        with lock:
            seen.append(x)
        rendezvous.wait()
        raise RuntimeError("synthetic failure")

    with pytest.raises(RuntimeError, match="synthetic failure"):
        schedule_documents(range(6), work, concurrency=2)
    assert sorted(seen) == [0, 1]
