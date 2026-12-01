"""臨床テキスト中の日付をマスクする。"""
import re

# 対応形式: YYYY/MM/DD, YYYY-MM-DD, YYYY年M月D日（月日は 1〜2 桁）
DATE_RE = re.compile(r"\d{4}/\d{2}/\d{2}|\d{4}年\d{1,2}月\d{1,2}日")


def mask_dates(text: str, placeholder: str = "[DATE]") -> str:
    """YYYY/MM/DD・YYYY-MM-DD・YYYY年M月D日 形式の日付を placeholder に置き換える。"""
    return DATE_RE.sub(placeholder, text)


def mask_patient_ids(text: str) -> str:
    """8 桁の患者 ID を伏せる。"""
    return re.sub(r"(?<!\d)\d{8}(?!\d)", "[ID]", text)


def mask_all(text: str) -> str:
    return mask_patient_ids(mask_dates(text))
