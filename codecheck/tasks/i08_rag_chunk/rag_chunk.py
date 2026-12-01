"""RAG 用チャンク分割。"""


def split_sentences(text: str) -> list[str]:
    """改行と "。" で文に分割する（"。" は文末に残す）。空文は捨てる。"""
    raise NotImplementedError


def chunk_sentences(text: str, max_chars: int = 300, overlap: int = 1) -> list[str]:
    """文を max_chars 以下にまとめ、直前チャンクの末尾 overlap 文を引き継いでチャンク化する。"""
    raise NotImplementedError
