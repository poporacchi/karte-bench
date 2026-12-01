"""文単位のチャンク分割。"""


def split_sentences(text: str) -> list[str]:
    """"。" の直後で分割する。空白のみの文は捨てる。"""
    out = []
    buf = []
    for ch in text:
        buf.append(ch)
        if ch == "。":
            s = "".join(buf).strip()
            if s:
                out.append(s)
            buf = []
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def chunk(text: str, max_chars: int) -> list[str]:
    """文を順に詰め、合計が max_chars を超えない範囲でまとめる。1 文で超える場合は単独チャンク。"""
    if max_chars < 1:
        raise ValueError("max_chars は 1 以上")
    chunks: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for s in split_sentences(text):
        if cur and cur_len + len(s) > max_chars:
            chunks.append("".join(cur))
            cur, cur_len = [], 0
        cur.append(s)
        cur_len += len(s)
    if cur:
        chunks.append("".join(cur))
    return chunks
