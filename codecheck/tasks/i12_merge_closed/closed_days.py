"""休診期間のマージと判定。"""


def merge_closed_ranges(ranges: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """重複・隣接する (start, end) 期間をまとめ、start 昇順で返す。両端含む。"""
    raise NotImplementedError


def is_closed(ranges: list[tuple[str, str]], day: str) -> bool:
    """day がいずれかの期間に含まれれば True。"""
    raise NotImplementedError
