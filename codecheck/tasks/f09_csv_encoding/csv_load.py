"""処方 CSV の読み込み。"""
import csv
from collections import Counter


def load_rows(path: str) -> list[dict]:
    """CSV（UTF-8 / BOM 付き UTF-8 / cp932）を dict のリストとして読む。"""
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def count_by_drug(path: str) -> dict[str, int]:
    """drug 列ごとの行数。"""
    return dict(Counter(r["drug"] for r in load_rows(path)))
