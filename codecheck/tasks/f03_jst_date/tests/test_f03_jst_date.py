import sys; sys.path.insert(0, ".")
from jst_util import jst_date_str, group_by_jst_day


def test_utc_crosses_midnight():
    assert jst_date_str("2026-10-05T16:00:00Z") == "2026-10-06"
    assert jst_date_str("2026-10-05T14:59:59Z") == "2026-10-05"
    assert jst_date_str("2026-10-05T15:00:00+00:00") == "2026-10-06"


def test_year_end():
    assert jst_date_str("2026-12-31T15:00:00Z") == "2027-01-01"
    assert jst_date_str("2026-12-31T14:59:59Z") == "2026-12-31"


def test_other_offsets():
    assert jst_date_str("2026-10-06T01:00:00+09:00") == "2026-10-06"
    assert jst_date_str("2026-10-05T08:30:00-08:00") == "2026-10-06"


def test_naive_is_jst():
    assert jst_date_str("2026-10-06T01:00:00") == "2026-10-06"
    assert jst_date_str("2026-10-05T23:59:59") == "2026-10-05"


def test_group():
    entries = [
        {"ts": "2026-10-05T16:00:00Z", "msg": "a"},
        {"ts": "2026-10-06T01:00:00+09:00", "msg": "b"},
        {"ts": "2026-10-05T10:00:00Z", "msg": "c"},
    ]
    g = group_by_jst_day(entries)
    assert sorted(g) == ["2026-10-05", "2026-10-06"]
    assert [e["msg"] for e in g["2026-10-06"]] == ["a", "b"]
    assert [e["msg"] for e in g["2026-10-05"]] == ["c"]
