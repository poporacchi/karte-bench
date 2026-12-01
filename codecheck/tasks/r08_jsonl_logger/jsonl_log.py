"""JSONL ログ出力。"""
import json
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))


def log_info(path: str, msg: str, **fields) -> None:
    rec = {"ts": datetime.now(JST).isoformat(timespec="seconds"), "level": "INFO", "msg": msg}
    rec.update(fields)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def log_warn(path: str, msg: str, **fields) -> None:
    rec = {"ts": datetime.now(JST).isoformat(timespec="seconds"), "level": "WARN", "msg": msg}
    rec.update(fields)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def log_error(path: str, msg: str, **fields) -> None:
    rec = {"ts": datetime.now(JST).isoformat(timespec="seconds"), "level": "ERROR", "msg": msg}
    rec.update(fields)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
