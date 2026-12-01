import sys; sys.path.insert(0, ".")
from datetime import date
import pytest
from age_calc import age_at, age_band


def test_basic():
    assert age_at(date(1950, 10, 6), date(2026, 10, 6)) == 76
    assert age_at(date(1950, 10, 7), date(2026, 10, 6)) == 75
    assert age_at(date(1950, 10, 5), date(2026, 10, 6)) == 76


def test_string_input():
    assert age_at("1960-01-01", "2026-10-06") == 66


def test_leap_day_birth():
    assert age_at(date(1960, 2, 29), date(2026, 2, 28)) == 65
    assert age_at(date(1960, 2, 29), date(2026, 3, 1)) == 66
    assert age_at(date(1960, 2, 29), date(2024, 2, 29)) == 64
    assert age_at(date(1960, 2, 29), date(2024, 2, 28)) == 63


def test_year_end():
    assert age_at(date(2000, 12, 31), date(2026, 12, 30)) == 25
    assert age_at(date(2000, 12, 31), date(2026, 12, 31)) == 26
    assert age_at(date(2000, 1, 1), date(2026, 12, 31)) == 26


def test_same_day_zero():
    assert age_at(date(2026, 10, 6), date(2026, 10, 6)) == 0


def test_ref_before_birth():
    with pytest.raises(ValueError):
        age_at(date(2026, 10, 7), date(2026, 10, 6))


def test_bands():
    assert age_band(0) == "64歳以下"
    assert age_band(64) == "64歳以下"
    assert age_band(65) == "前期高齢者"
    assert age_band(74) == "前期高齢者"
    assert age_band(75) == "後期高齢者"
    assert age_band(101) == "後期高齢者"
    with pytest.raises(ValueError):
        age_band(-1)
