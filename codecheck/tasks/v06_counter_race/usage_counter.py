"""Discord bot の利用回数カウンタ（スレッドプールから呼ばれる）。"""
import json
import os
from concurrent.futures import ThreadPoolExecutor

COUNTER_PATH = os.path.expanduser("~/.openclaw/usage.json")
_executor = ThreadPoolExecutor(max_workers=4)


def _load(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def increment_count(user_id: str, path: str = COUNTER_PATH) -> int:
    """ユーザーの利用回数を 1 増やして新しい値を返す。"""
    data = _load(path)
    data[user_id] = data.get(user_id, 0) + 1
    _save(path, data)
    return data[user_id]


def on_message(user_id: str) -> None:
    """メッセージごとにワーカースレッドでカウントを更新する。"""
    _executor.submit(increment_count, user_id)
