"""診療メモの主訴分類。"""


def classify(text: str) -> str:
    """メモ本文から主訴カテゴリを返す。"""
    t = text
    if "頭痛" in t or "片頭痛" in t or "偏頭痛" in t:
        return "頭痛"
    if "めまい" in t or "ふらつき" in t or "眩暈" in t:
        return "めまい"
    if "もの忘れ" in t or "物忘れ" in t or "認知" in t or "MMSE" in t:
        return "認知症"
    if "ふるえ" in t or "振戦" in t or "パーキンソン" in t or "すくみ" in t:
        return "パーキンソン"
    if "しびれ" in t or "痺れ" in t:
        return "しびれ"
    return "その他"


def classify_all(texts: list[str]) -> dict[str, int]:
    """カテゴリごとの件数。"""
    counts: dict[str, int] = {}
    for t in texts:
        c = classify(t)
        if c in counts:
            counts[c] += 1
        else:
            counts[c] = 1
    return counts
