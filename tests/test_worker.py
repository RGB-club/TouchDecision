import threading
import time

import pytest

from decision_worker import Worker


def wait(worker):
    for _ in range(200):
        got = worker.poll()
        if got:
            return got
        time.sleep(0.01)
    raise AssertionError("no outcome")


def test_result_error_and_one_at_a_time():
    worker, go = Worker(), threading.Event()
    worker.start(lambda: go.wait(5) and 42)
    assert worker.busy and worker.poll() is None
    with pytest.raises(RuntimeError):
        worker.start(lambda: 1)
    go.set()
    assert wait(worker) == (42, None) and not worker.busy and worker.poll() is None
    worker.start(lambda: 1 / 0)
    assert isinstance(wait(worker)[1], ZeroDivisionError)


def test_dropped_outcomes_never_arrive():
    worker, go = Worker(), threading.Event()
    worker.start(lambda: go.wait(5) and "old")
    worker.drop()
    worker.start(lambda: "new")
    go.set()
    assert wait(worker) == ("new", None)
    time.sleep(0.05)
    assert worker.poll() is None
