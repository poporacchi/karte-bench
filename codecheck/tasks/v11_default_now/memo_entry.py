"""メモエントリの生成。"""
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))


def make_entry(text: str, tags: tuple[str, ...] = (), ts: datetime = datetime.now(JST)) -> dict:
    """入力テキストからタイムスタンプ付きのメモエントリを作る。ts 省略時は現在時刻。"""
    return {
        "ts": ts.isoformat(timespec="seconds"),
        "text": text.strip(),
        "tags": list(tags),
    }


def make_entries(texts: list[str]) -> list[dict]:
    return [make_entry(t) for t in texts if t.strip()]
