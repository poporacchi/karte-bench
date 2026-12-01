import sys; sys.path.insert(0, ".")
from datetime import date
from mmse_trend import annual_change, trend_label


def test_less_than_a_year():
    pts = [(date(2026, 1, 1), 24), (date(2026, 7, 1), 21)]
    assert annual_change(pts) == -6.05


def test_fractional_years():
    pts = [(date(2024, 1, 1), 26), (date(2025, 7, 1), 23)]  # 547 日
    assert annual_change(pts) == -2.0


def test_unsorted_input():
    pts = [(date(2026, 7, 1), 21), (date(2026, 1, 1), 24)]
    assert annual_change(pts) == -6.05


def test_two_years_plus():
    pts = [(date(2024, 1, 1), 28), (date(2025, 1, 1), 27), (date(2026, 1, 1), 24)]
    assert annual_change(pts) == -2.0


def test_insufficient():
    assert annual_change([]) is None
    assert annual_change([(date(2026, 1, 1), 24)]) is None
    assert annual_change([(date(2026, 1, 1), 24), (date(2026, 1, 1), 25)]) is None


def test_labels():
    assert trend_label(None) == "判定不能"
    assert trend_label(-6.05) == "悪化"
    assert trend_label(-2.0) == "悪化"
    assert trend_label(-1.99) == "安定"
    assert trend_label(1.5) == "安定"
    assert trend_label(2.0) == "改善"
