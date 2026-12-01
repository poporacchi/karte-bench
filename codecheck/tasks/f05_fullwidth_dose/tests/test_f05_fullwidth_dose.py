import sys; sys.path.insert(0, ".")
import pytest
from dose_parse import parse_dose, total_daily_dose_mg


def test_halfwidth():
    assert parse_dose("ドネペジル 5mg 分1") == (5.0, "mg")
    assert parse_dose("レボドパ 0.25 g") == (0.25, "g")
    assert parse_dose("ビタミンB12 500mcg") == (500.0, "μg")
    assert parse_dose("プラミペキソール 125μg") == (125.0, "μg")


def test_fullwidth():
    assert parse_dose("ドネペジル　５ｍｇ") == (5.0, "mg")
    assert parse_dose("プラミペキソール ０.２５ｍｇ") == (0.25, "mg")
    assert parse_dose("１０ ｍｇ") == (10.0, "mg")
    assert parse_dose("リバスチグミン 5㎎") == (5.0, "mg")


def test_not_found():
    with pytest.raises(ValueError):
        parse_dose("ドネペジル 内服中")
    with pytest.raises(ValueError):
        parse_dose("")


def test_total():
    assert total_daily_dose_mg(["5mg", "１０ｍｇ", "0.5g", "500mcg"]) == pytest.approx(515.5)
    assert total_daily_dose_mg([]) == 0.0
