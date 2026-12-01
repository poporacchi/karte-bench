"""用量表記の解析。"""
import re

DOSE_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(mg|mcg|μg|g)\b", re.IGNORECASE)

_TO_MG = {"mg": 1.0, "g": 1000.0, "μg": 0.001}


def parse_dose(text: str) -> tuple[float, str]:
    """"ドネペジル 5mg" のような文字列から (5.0, "mg") を取り出す。"""
    m = DOSE_RE.search(text)
    if not m:
        raise ValueError(f"用量が見つかりません: {text!r}")
    value = float(m.group(1))
    unit = m.group(2).lower()
    if unit == "mcg":
        unit = "μg"
    return value, unit


def total_daily_dose_mg(items: list[str]) -> float:
    """複数の用量表記を mg に換算して合計する。"""
    total = 0.0
    for item in items:
        value, unit = parse_dose(item)
        total += value * _TO_MG[unit]
    return total
