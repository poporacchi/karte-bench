"""JSONL ログの追記とローテーション。"""
import json
import os


def rotate(path: str, backups: int = 3) -> None:
    """path -> path.1 -> path.2 ... と世代をずらす。最古の世代は削除する。"""
    if not os.path.exists(path):
        return
    for i in range(1, backups):
        src = f"{path}.{i}"
        dst = f"{path}.{i + 1}"
        if os.path.exists(src):
            os.replace(src, dst)
    os.replace(path, f"{path}.1")


def append_jsonl(path: str, record: dict, max_bytes: int = 1_000_000, backups: int = 3) -> None:
    """record を 1 行 JSON として追記する。サイズ超過なら先にローテーションする。"""
    line = json.dumps(record, ensure_ascii=False) + "\n"
    size = os.path.getsize(path) if os.path.exists(path) else 0
    if size + len(line.encode("utf-8")) > max_bytes:
        rotate(path, backups)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
