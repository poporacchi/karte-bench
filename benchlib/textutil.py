"""採点で共通に使う文字列処理。言い回しではなく値で照合するための部品。"""
from __future__ import annotations

import json
import re
import unicodedata


def nf(s) -> str:
    """全角→半角（NFKC）、空白除去、〜の統一"""
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"\s+", "", s).replace("~", "〜").replace("－", "-")


def split_think(content: str | None, reasoning: str | None = None) -> tuple[str, str]:
    """本文と思考を分ける。閉じていない <think>（打ち切り）も思考として扱い、本文に混ぜない。"""
    c, r = content or "", reasoning or ""
    if "</think>" in c:
        pre, post = c.rsplit("</think>", 1)
        r += pre.replace("<think>", "")
        c = post
    elif "<think>" in c:
        pre, post = c.split("<think>", 1)
        r += post
        c = pre
    return c.strip(), r


# ---- 数値
NUM_RE = re.compile(r"[<>≦≧]?\d[\d,]*(?:\.\d+)?")


def numbers(s: str) -> set[str]:
    """文中の数値（桁区切りカンマは除く、<0.001 の不等号は残す）"""
    return {x.replace(",", "") for x in NUM_RE.findall(nf(s))}


def strip_list_markers(s: str) -> str:
    """行頭の箇条書き番号（1. 2) ①・- など）を消す。番号を事実として数えないため"""
    pat = re.compile(r"(?m)^\s*(?:\(?\d{1,2}[.)．、](?!\d)|[①-⑳]|[-*・•])\s*")
    prev = None
    while prev != s:                      # 「3. 4. 合計」のような重なりも消す
        prev, s = s, pat.sub("", s)
    return s


def contains_value(text: str, value: str) -> bool:
    """値の境界つき包含。「2週」が「12週」に一致しない、「4週」が「24週」に一致しない"""
    t, v = nf(text).lower(), nf(value).lower()
    if not v:
        return False
    if re.search(r"\d", v):
        return re.search(r"(?<![\d.])" + re.escape(v) + r"(?![\d])", t) is not None
    return v in t


# ---- 日付
def iso_dates(s: str) -> set[str]:
    """ISO形式の日付・日時を正規化して取り出す（2026-3-5 も 2026-03-05 にそろえる）"""
    out = set()
    for y, m, d, rest in re.findall(r"(\d{4})-(\d{1,2})-(\d{1,2})(T\d{2}:\d{2}(?:\+09:00)?)?", nf(s)):
        out.add(f"{int(y):04d}-{int(m):02d}-{int(d):02d}" + (rest or "").replace("+09:00", ""))
    return out


def ja_dates(s: str) -> set[str]:
    """「2026年3月5日」「2026/3/5」「2026-03-05」をすべて 2026-03-05 に（資料と回答の照合用）"""
    t = nf(s)
    out = set()
    for y, m, d in re.findall(r"(\d{4})[年/\-.](\d{1,2})[月/\-.](\d{1,2})日?", t):
        out.add(f"{int(y):04d}-{int(m):02d}-{int(d):02d}")
    for y, m in re.findall(r"(\d{4})年(\d{1,2})月(?!\d)", t):
        out.add(f"{int(y):04d}-{int(m):02d}")
    return out


def date_only(d: str) -> str:
    return d.split("T")[0]


# ---- 回答の取り出し
def answer_section(ans: str, marker: str = "答え") -> tuple[str, bool]:
    """最後の「答え:」以降を返す。なければ全体（第2値 False）"""
    m = list(re.finditer(marker + r"\s*[:：]", ans))
    if not m:
        return ans, False
    return ans[m[-1].end():], True


def first_json_object(ans: str):
    """最初の { から JSON を1つだけ読む（後ろの説明文に { があっても壊れない）"""
    s = re.sub(r"```(?:json)?", "", ans)
    i = s.find("{")
    while i != -1:
        try:
            obj, _ = json.JSONDecoder().raw_decode(s[i:])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
        i = s.find("{", i + 1)
    return None


def repetition_score(text: str, n: int = 12, tail: int = 4000) -> float | None:
    """末尾 tail 文字の n文字片のうち、ユニークな割合（低いほど同じ文の繰り返し）"""
    t = re.sub(r"\s+", " ", text or "")[-tail:]
    if len(t) < n * 10:
        return None
    grams = [t[i:i + n] for i in range(len(t) - n + 1)]
    return round(len(set(grams)) / len(grams), 3)
