"""MMSE 経過の要約。"""
from datetime import date


def annual_change(points: list[tuple[date, int]]):
    """最初と最後の測定点から年あたりの変化量を返す。点が足りなければ None。"""
    if len(points) < 2:
        return None
    pts = sorted(points)
    (d0, s0), (d1, s1) = pts[0], pts[-1]
    years = (d1 - d0).days // 365
    return round((s1 - s0) / years, 2)


def trend_label(change) -> str:
    if change is None:
        return "判定不能"
    if change <= -2:
        return "悪化"
    if change >= 2:
        return "改善"
    return "安定"
