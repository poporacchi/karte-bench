"""休診期間（両端含む）のマージ。"""
from datetime import date, timedelta


def merge_ranges(ranges: list[tuple[date, date]]) -> list[tuple[date, date]]:
    """重なる、または隣接する（end の翌日が次の start）期間をまとめ、start 昇順で返す。"""
    for s, e in ranges:
        if s > e:
            raise ValueError(f"start > end: {s} > {e}")
    merged: list[tuple[date, date]] = []
    for s, e in sorted(ranges):
        if merged and s <= merged[-1][1] + timedelta(days=1):
            last_s, last_e = merged[-1]
            merged[-1] = (last_s, max(last_e, e))
        else:
            merged.append((s, e))
    return merged


def total_closed_days(ranges: list[tuple[date, date]]) -> int:
    """マージ後の休診日数の合計（両端含む）。"""
    return sum((e - s).days + 1 for s, e in merge_ranges(ranges))
