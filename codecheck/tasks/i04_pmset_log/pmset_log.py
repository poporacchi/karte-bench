"""pmset -g log の解析。"""
from datetime import datetime


def parse_pmset_log(text: str) -> list[dict]:
    """pmset -g log の出力を {"time", "domain", "message"} の dict のリストにする。

    形式に合わない行は無視する。time はタイムゾーン付き datetime。
    """
    raise NotImplementedError


def last_wake(entries: list[dict]):
    """domain が Wake / DarkWake のうち最新の time を返す。なければ None。"""
    raise NotImplementedError
