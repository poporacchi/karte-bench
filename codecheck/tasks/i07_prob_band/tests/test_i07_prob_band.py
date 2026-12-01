import sys; sys.path.insert(0, ".")
import pytest
from prob_band import classify_probability, band_label


@pytest.mark.parametrize("p,exp", [
    (0.0, "low"), (0.29, "low"), (0.3, "mid"), (0.5, "mid"), (0.69, "mid"), (0.7, "high"), (1.0, "high"), (1, "high"), (0, "low"),
])
def test_numeric(p, exp):
    assert classify_probability(p) == exp


@pytest.mark.parametrize("p,exp", [
    ("0.45", "mid"), ("45%", "mid"), ("１２％", "low"), (" 70% ", "high"), ("0", "low"), ("100%", "high"),
])
def test_string(p, exp):
    assert classify_probability(p) == exp


def test_none_unknown():
    assert classify_probability(None) == "unknown"


def test_custom_thresholds():
    assert classify_probability(0.5, low=0.1, high=0.55) == "mid"
    assert classify_probability(0.5, low=0.1, high=0.5) == "high"


@pytest.mark.parametrize("p", [-0.1, 1.01, "abc", "150%", ""])
def test_invalid_value(p):
    with pytest.raises(ValueError):
        classify_probability(p)


@pytest.mark.parametrize("low,high", [(0.7, 0.3), (0.5, 0.5), (-0.1, 0.5), (0.2, 1.5)])
def test_invalid_thresholds(low, high):
    with pytest.raises(ValueError):
        classify_probability(0.5, low=low, high=high)


def test_labels():
    assert [band_label(b) for b in ("low", "mid", "high", "unknown")] == ["低", "中", "高", "判定不能"]
    with pytest.raises(ValueError):
        band_label("very_high")
