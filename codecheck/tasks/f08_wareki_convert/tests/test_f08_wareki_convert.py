import sys; sys.path.insert(0, ".")
from datetime import date
import pytest
from wareki import to_wareki


def test_normal():
    assert to_wareki(date(2026, 10, 6)) == "令和8年10月6日"
    assert to_wareki(date(2000, 1, 1)) == "平成12年1月1日"
    assert to_wareki(date(1960, 2, 29)) == "昭和35年2月29日"


def test_reiwa_boundary():
    assert to_wareki(date(2019, 4, 30)) == "平成31年4月30日"
    assert to_wareki(date(2019, 5, 1)) == "令和元年5月1日"
    assert to_wareki(date(2019, 12, 31)) == "令和元年12月31日"
    assert to_wareki(date(2020, 1, 1)) == "令和2年1月1日"


def test_heisei_boundary():
    assert to_wareki(date(1989, 1, 7)) == "昭和64年1月7日"
    assert to_wareki(date(1989, 1, 8)) == "平成元年1月8日"


def test_showa_taisho_boundary():
    assert to_wareki(date(1926, 12, 24)) == "大正15年12月24日"
    assert to_wareki(date(1926, 12, 25)) == "昭和元年12月25日"
    assert to_wareki(date(1912, 7, 30)) == "大正元年7月30日"


def test_before_taisho():
    with pytest.raises(ValueError):
        to_wareki(date(1912, 7, 29))
