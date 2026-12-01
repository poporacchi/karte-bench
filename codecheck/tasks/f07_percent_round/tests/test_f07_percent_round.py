import sys; sys.path.insert(0, ".")
import pytest
from rate_format import format_percent, format_rate


@pytest.mark.parametrize("n,total,exp", [
    (1, 8, "13%"), (1, 40, "3%"), (1, 200, "1%"), (3, 40, "8%"), (5, 8, "63%"), (7, 8, "88%"),
])
def test_half_up(n, total, exp):
    assert format_percent(n, total) == exp


@pytest.mark.parametrize("n,total,exp", [
    (0, 5, "0%"), (5, 5, "100%"), (1, 3, "33%"), (2, 3, "67%"), (9, 10, "90%"), (1, 1000, "0%"),
])
def test_normal(n, total, exp):
    assert format_percent(n, total) == exp


def test_zero_total():
    assert format_percent(0, 0) == "-"
    assert format_rate(0, 0) == "0/0 (-)"


def test_format_rate():
    assert format_rate(3, 40, ) == "3/40 (8%)"
    assert format_rate(1, 40) == "1/40 (3%)"
