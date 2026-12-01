"""臨床メモの簡易マスキング。"""
import re

BRACKET_RE = re.compile(r"【.*】")
ID_RE = re.compile(r"ID[:：]\s*\d{6,}")


def mask_brackets(text: str) -> str:
    """【...】を【***】に置き換える。"""
    return BRACKET_RE.sub("【***】", text)


def mask_ids(text: str) -> str:
    """"ID:12345678" 形式の患者 ID を "ID:***" に置き換える。"""
    return ID_RE.sub("ID:***", text)


def mask_all(text: str) -> str:
    return mask_ids(mask_brackets(text))
