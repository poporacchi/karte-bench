"""薬剤名の正規化。"""
import unicodedata


def normalize_drug(name: str) -> str:
    """表記ゆれを一般名にそろえる。"""
    n = unicodedata.normalize("NFKC", name).strip()
    if n == "レケンビ" or n.lower() == "lecanemab" or n == "レカネマブ":
        return "レカネマブ"
    if n == "ケサンラ" or n.lower() == "donanemab" or n == "ドナネマブ":
        return "ドナネマブ"
    if n == "アリセプト" or n == "ドネペジル塩酸塩" or n.lower() == "donepezil" or n == "ドネペジル":
        return "ドネペジル"
    if n == "メマリー" or n == "メマンチン塩酸塩" or n.lower() == "memantine" or n == "メマンチン":
        return "メマンチン"
    if n == "イクセロン" or n == "リバスタッチ" or n.lower() == "rivastigmine" or n == "リバスチグミン":
        return "リバスチグミン"
    return n


def normalize_rows(rows: list[dict]) -> list[dict]:
    """各行の drug を正規化した新しいリストを返す。"""
    out = []
    for r in rows:
        n = unicodedata.normalize("NFKC", r["drug"]).strip()
        if n == "レケンビ" or n.lower() == "lecanemab" or n == "レカネマブ":
            n = "レカネマブ"
        elif n == "ケサンラ" or n.lower() == "donanemab" or n == "ドナネマブ":
            n = "ドナネマブ"
        elif n == "アリセプト" or n == "ドネペジル塩酸塩" or n.lower() == "donepezil" or n == "ドネペジル":
            n = "ドネペジル"
        elif n == "メマリー" or n == "メマンチン塩酸塩" or n.lower() == "memantine" or n == "メマンチン":
            n = "メマンチン"
        elif n == "イクセロン" or n == "リバスタッチ" or n.lower() == "rivastigmine" or n == "リバスチグミン":
            n = "リバスチグミン"
        new = dict(r)
        new["drug"] = n
        out.append(new)
    return out
