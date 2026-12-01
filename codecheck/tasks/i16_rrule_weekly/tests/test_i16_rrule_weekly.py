import sys; sys.path.insert(0, ".")
from datetime import date
import pytest
from rrule_weekly import expand_weekly


def test_byday_count_from_tuesday():
    # 2026-10-06 は火曜
    out = expand_weekly(date(2026, 10, 6), "FREQ=WEEKLY;BYDAY=MO,WE;COUNT=5")
    assert out == [date(2026, 10, 7), date(2026, 10, 12), date(2026, 10, 14), date(2026, 10, 19), date(2026, 10, 21)]


def test_until_inclusive_with_time():
    out = expand_weekly(date(2026, 10, 5), "FREQ=WEEKLY;BYDAY=MO;UNTIL=20261019T000000Z")
    assert out == [date(2026, 10, 5), date(2026, 10, 12), date(2026, 10, 19)]


def test_interval_two_weeks():
    out = expand_weekly(date(2026, 10, 7), "freq=weekly;interval=2;byday=we,fr;count=4")
    assert out == [date(2026, 10, 7), date(2026, 10, 9), date(2026, 10, 21), date(2026, 10, 23)]


def test_no_byday_uses_dtstart_weekday_and_year_crossing():
    out = expand_weekly(date(2026, 12, 28), "FREQ=WEEKLY;COUNT=3;")
    assert out == [date(2026, 12, 28), date(2027, 1, 4), date(2027, 1, 11)]


def test_limit_without_count_or_until():
    out = expand_weekly(date(2026, 1, 1), "FREQ=WEEKLY", limit=7)
    assert len(out) == 7
    assert out[0] == date(2026, 1, 1)


def test_count_capped_by_limit():
    assert len(expand_weekly(date(2026, 1, 1), "FREQ=WEEKLY;COUNT=50", limit=5)) == 5


def test_until_before_start():
    assert expand_weekly(date(2026, 10, 5), "FREQ=WEEKLY;UNTIL=20261001") == []


def test_errors():
    with pytest.raises(ValueError):
        expand_weekly(date(2026, 1, 1), "FREQ=DAILY;COUNT=3")
    with pytest.raises(ValueError):
        expand_weekly(date(2026, 1, 1), "BYDAY=MO;COUNT=3")
    with pytest.raises(ValueError):
        expand_weekly(date(2026, 1, 1), "FREQ=WEEKLY;INTERVAL=0")
