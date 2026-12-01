import sys; sys.path.insert(0, ".")
import pytest
from closed_days import merge_closed_ranges, is_closed


def test_overlap_and_adjacent():
    r = [("2026-08-13", "2026-08-15"), ("2026-08-14", "2026-08-16"), ("2026-08-17", "2026-08-17"), ("2026-08-20", "2026-08-21")]
    assert merge_closed_ranges(r) == [("2026-08-13", "2026-08-17"), ("2026-08-20", "2026-08-21")]


def test_year_crossing_adjacent():
    r = [("2027-01-01", "2027-01-03"), ("2026-12-29", "2026-12-31")]
    assert merge_closed_ranges(r) == [("2026-12-29", "2027-01-03")]


def test_month_end_adjacent():
    assert merge_closed_ranges([("2026-03-01", "2026-03-02"), ("2026-02-27", "2026-02-28")]) == [("2026-02-27", "2026-03-02")]
    assert merge_closed_ranges([("2026-03-02", "2026-03-02"), ("2026-02-27", "2026-02-28")]) == [("2026-02-27", "2026-02-28"), ("2026-03-02", "2026-03-02")]


def test_contained():
    assert merge_closed_ranges([("2026-05-01", "2026-05-10"), ("2026-05-03", "2026-05-04")]) == [("2026-05-01", "2026-05-10")]


def test_empty():
    assert merge_closed_ranges([]) == []


def test_invalid():
    with pytest.raises(ValueError):
        merge_closed_ranges([("2026-05-10", "2026-05-01")])
    with pytest.raises(ValueError):
        merge_closed_ranges([("2026/05/01", "2026-05-02")])


def test_is_closed():
    r = [("2026-08-14", "2026-08-16"), ("2026-12-29", "2027-01-03")]
    assert is_closed(r, "2026-08-14")
    assert is_closed(r, "2026-08-16")
    assert is_closed(r, "2027-01-01")
    assert not is_closed(r, "2026-08-17")
    assert not is_closed([], "2026-08-17")
