import sys; sys.path.insert(0, ".")
from datetime import date
from visit_schedule import add_months, next_visits


def test_month_end_clamp():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)
    assert add_months(date(2026, 3, 31), -1) == date(2026, 2, 28)


def test_december():
    assert add_months(date(2026, 11, 30), 1) == date(2026, 12, 30)
    assert add_months(date(2026, 1, 31), 11) == date(2026, 12, 31)
    assert add_months(date(2025, 12, 1), 12) == date(2026, 12, 1)


def test_year_rollover():
    assert add_months(date(2026, 12, 15), 1) == date(2027, 1, 15)
    assert add_months(date(2026, 1, 15), -1) == date(2025, 12, 15)
    assert add_months(date(2026, 10, 6), 15) == date(2028, 1, 6)
    assert add_months(date(2026, 1, 6), -13) == date(2024, 12, 6)


def test_zero():
    assert add_months(date(2026, 6, 15), 0) == date(2026, 6, 15)


def test_next_visits():
    assert next_visits(date(2026, 10, 31), 1, 3) == [date(2026, 11, 30), date(2026, 12, 31), date(2027, 1, 31)]
    assert next_visits(date(2026, 8, 31), 6, 2) == [date(2027, 2, 28), date(2027, 8, 31)]
