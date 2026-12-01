"""文リストの重なり付き窓分割。"""


def sliding_windows(items: list, size: int, step: int) -> list[list]:
    """items を長さ size、開始位置が step ずつ進む窓に分ける。末尾の窓は短くてよい。"""
    if size < 1 or step < 1:
        raise ValueError("size と step は 1 以上")
    if not items:
        return []
    if len(items) <= size:
        return [list(items)]
    return [list(items[i:i + size]) for i in range(0, len(items) - size, step)]


def chunk_with_overlap(sentences: list[str], size: int, overlap: int) -> list[list[str]]:
    """size 文ずつ、overlap 文を重ねて分割する。"""
    if overlap >= size:
        raise ValueError("overlap は size 未満")
    return sliding_windows(sentences, size, size - overlap)
