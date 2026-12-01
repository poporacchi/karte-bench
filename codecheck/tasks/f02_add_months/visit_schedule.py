"""外来の次回予約日の計算。"""
import calendar
from datetime import date


def add_months(d: date, n: int) -> date:
    """d の n か月後（前）の同日を返す。存在しない日は月末に丸める。"""
    total = d.month + n
    year = d.year + (total - 1) // 12
    month = total % 12
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last))


def next_visits(start: date, interval_months: int, count: int) -> list[date]:
    """start から interval_months ごとの予約日を count 個返す（start 自身は含まない）。"""
    return [add_months(start, interval_months * i) for i in range(1, count + 1)]
