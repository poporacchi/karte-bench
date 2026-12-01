"""西暦→和暦変換。"""
from datetime import date


def to_wareki(d: date) -> str:
    """date を "令和8年10月6日" 形式にする。1 年目は "元年"。"""
    if d.year >= 2019:
        era, y = "令和", d.year - 2018
    elif d.year >= 1989:
        era, y = "平成", d.year - 1988
    elif d.year >= 1926:
        era, y = "昭和", d.year - 1925
    elif d.year >= 1912:
        era, y = "大正", d.year - 1911
    else:
        raise ValueError("大正より前の日付は未対応です")
    year_str = "元" if y == 1 else str(y)
    return f"{era}{year_str}年{d.month}月{d.day}日"
