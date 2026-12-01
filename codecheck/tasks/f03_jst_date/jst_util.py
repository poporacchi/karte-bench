"""JST の日付ユーティリティ。"""
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))


def parse_iso(s: str) -> datetime:
    """ISO 8601 文字列を datetime にする。末尾 Z は UTC として扱う。"""
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def jst_date_str(iso: str) -> str:
    """ISO 日時文字列を JST での日付 'YYYY-MM-DD' にする。オフセット無しは JST とみなす。"""
    dt = parse_iso(iso)
    return dt.strftime("%Y-%m-%d")


def group_by_jst_day(entries: list[dict]) -> dict[str, list[dict]]:
    """entries を JST の日付ごとにまとめる。"""
    out: dict[str, list[dict]] = {}
    for e in entries:
        out.setdefault(jst_date_str(e["ts"]), []).append(e)
    return out
