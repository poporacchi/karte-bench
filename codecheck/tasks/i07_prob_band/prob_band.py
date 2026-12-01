"""確率の 3 段階分類。"""


def classify_probability(p, low: float = 0.3, high: float = 0.7) -> str:
    """p を "low"/"mid"/"high" に分類する。None は "unknown"。

    p は数値または "0.45" / "45%" のような文字列。範囲外・不正値は ValueError。
    """
    raise NotImplementedError


def band_label(band: str) -> str:
    """"low"→"低", "mid"→"中", "high"→"高", "unknown"→"判定不能"。"""
    raise NotImplementedError
