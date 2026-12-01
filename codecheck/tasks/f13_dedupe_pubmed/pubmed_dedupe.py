"""文献レコードの重複除去。"""


def normalize_doi(doi):
    """DOI 文字列を比較用に正規化する。None/空は None。"""
    if not doi:
        return None
    return doi.strip()


def dedupe_articles(records: list[dict]) -> list[dict]:
    """pmid または DOI が一致するレコードを重複として除く（先勝ち）。"""
    seen = set()
    out = []
    for r in records:
        key = normalize_doi(r.get("doi")) or r.get("pmid")
        if key is None:
            out.append(r)
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out
