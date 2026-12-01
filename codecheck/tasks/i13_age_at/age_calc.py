"""年齢計算。"""
from datetime import date


def age_at(birth, ref) -> int:
    """基準日 ref 時点の満年齢。birth/ref は date または "YYYY-MM-DD"。ref < birth は ValueError。"""
    raise NotImplementedError


def age_band(age: int) -> str:
    """64歳以下 / 前期高齢者(65-74) / 後期高齢者(75-)。"""
    raise NotImplementedError
