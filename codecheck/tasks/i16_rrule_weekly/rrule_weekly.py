"""週次 RRULE の展開。"""
from datetime import date


def expand_weekly(dtstart: date, rrule: str, limit: int = 100) -> list[date]:
    """FREQ=WEEKLY の RRULE（BYDAY/INTERVAL/COUNT/UNTIL）を dtstart から展開する。"""
    raise NotImplementedError
