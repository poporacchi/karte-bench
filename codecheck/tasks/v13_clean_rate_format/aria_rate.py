"""ARIA 発生率の表示。"""
from decimal import Decimal, ROUND_HALF_UP


def percent_half_up(n: int, total: int, digits: int = 1) -> str:
    """n/total を四捨五入で小数 digits 桁のパーセント文字列にする。total が 0 なら "-"。"""
    if total == 0:
        return "-"
    q = Decimal(1).scaleb(-digits)  # digits=1 -> Decimal("0.1")
    pct = (Decimal(n) * 100 / Decimal(total)).quantize(q, rounding=ROUND_HALF_UP)
    return f"{pct}%"


def format_rate(n: int, total: int) -> str:
    """"3/40 (7.5%)" のような表記。"""
    return f"{n}/{total} ({percent_half_up(n, total)})"


def aria_summary(aria_e: int, aria_h: int, total: int) -> str:
    return "\n".join([
        f"ARIA-E: {format_rate(aria_e, total)}",
        f"ARIA-H: {format_rate(aria_h, total)}",
    ])
