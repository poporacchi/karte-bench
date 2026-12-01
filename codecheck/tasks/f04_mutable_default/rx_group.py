"""処方行のグループ化とメモのタグ付け。"""


def group_patients_by_drug(rows: list[dict], groups: dict = {}) -> dict:
    """rows を drug ごとに patient_id のリストへまとめる。"""
    for r in rows:
        groups.setdefault(r["drug"], []).append(r["patient_id"])
    return groups


def add_tags(memo: dict, tags: list = []) -> dict:
    """memo の tags に tags を追加した新しい dict を返す。"""
    new = dict(memo)
    existing = new.get("tags", [])
    existing.extend(tags)
    new["tags"] = existing
    return new
