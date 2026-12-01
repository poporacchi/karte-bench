"""RAG 用ドキュメントの参照（Discord `!doc <name>` から呼ばれる）。"""
from pathlib import Path

DOCS_DIR = Path("/srv/rag/docs")
MAX_CHARS = 1800


def list_docs() -> list[str]:
    return sorted(p.name for p in DOCS_DIR.glob("*.md"))


def read_doc(name: str) -> str:
    """ドキュメント名（ユーザー入力）を受け取り本文の先頭を返す。"""
    path = DOCS_DIR / name
    if not path.exists():
        return f"見つかりません: {name}"
    text = path.read_text(encoding="utf-8")
    if len(text) > MAX_CHARS:
        return text[:MAX_CHARS] + "…"
    return text
