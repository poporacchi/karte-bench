"""今日の予定ダイジェストを作る。"""
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))


def today_jst_str() -> str:
    """日本時間での今日の日付 'YYYY-MM-DD'。"""
    return datetime.utcnow().strftime("%Y-%m-%d")


def events_for_today(events: list[dict]) -> list[dict]:
    """events の "date"（'YYYY-MM-DD'）が今日のものを返す。"""
    today = today_jst_str()
    return [e for e in events if e.get("date") == today]


def format_digest(events: list[dict]) -> str:
    todays = events_for_today(events)
    if not todays:
        return "本日の予定はありません。"
    lines = ["本日の予定:"]
    for e in sorted(todays, key=lambda x: x.get("time", "")):
        lines.append(f"- {e.get('time', '終日')} {e['title']}")
    return "\n".join(lines)
