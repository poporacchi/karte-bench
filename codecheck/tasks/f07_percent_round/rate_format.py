"""ARIA 発生率などの表示用フォーマット。"""


def format_percent(n: int, total: int) -> str:
    """n/total を四捨五入した整数パーセント文字列にする。total が 0 なら "-"。"""
    if total == 0:
        return "-"
    return f"{round(n / total * 100)}%"


def format_rate(n: int, total: int) -> str:
    """"3/40 (8%)" のような表記。"""
    return f"{n}/{total} ({format_percent(n, total)})"
