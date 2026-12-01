import sys; sys.path.insert(0, ".")
import pytest
from retry import retry


def test_success_first_try():
    calls = []
    assert retry(lambda: "ok", sleep=calls.append) == "ok"
    assert calls == []


def test_fail_twice_then_success():
    n = {"i": 0}
    slept = []

    def fn():
        n["i"] += 1
        if n["i"] < 3:
            raise ConnectionError("x")
        return n["i"]

    assert retry(fn, attempts=5, base=0.5, factor=2.0, sleep=slept.append) == 3
    assert slept == [0.5, 1.0]


def test_all_fail_raises_last():
    slept = []
    k = {"i": 0}

    def fn():
        k["i"] += 1
        raise ValueError(f"fail{k['i']}")

    with pytest.raises(ValueError, match="fail3"):
        retry(fn, attempts=3, base=1, factor=3, sleep=slept.append)
    assert slept == [1, 3]


def test_non_retry_exception_immediate():
    slept = []

    def fn():
        raise KeyError("k")

    with pytest.raises(KeyError):
        retry(fn, attempts=5, retry_on=(ValueError,), sleep=slept.append)
    assert slept == []


def test_max_delay():
    slept = []

    def fn():
        raise RuntimeError

    with pytest.raises(RuntimeError):
        retry(fn, attempts=4, base=1, factor=10, max_delay=5, sleep=slept.append)
    assert slept == [1, 5, 5]


def test_attempts_one_no_sleep():
    slept = []
    with pytest.raises(RuntimeError):
        retry(lambda: (_ for _ in ()).throw(RuntimeError()), attempts=1, sleep=slept.append)
    assert slept == []


def test_attempts_zero():
    with pytest.raises(ValueError):
        retry(lambda: 1, attempts=0)
