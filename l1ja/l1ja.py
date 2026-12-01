#!/usr/bin/env python3
"""l1ja（karte-bench版）— 日本語部品（日付・数値転記・抽出）

  date    最後の「答え:」以降の日付で採点。正解の日付がすべてあり、正解にない日付が混ざっていないこと。
          曜日の矛盾がある問題は矛盾の指摘が必要、ない問題で矛盾と言えば不正解。
  number  正解欄の「…」にある数値がすべて書かれ、正解にない割合（%）が書かれていないこと（分数の内訳は任意）。
          有意かどうかの明記を求める問題は「有意差なし」等も必要。
  extract 最初の JSON を読み、項目ごとに値で照合（研究デザインは要素で照合）。

使い方（~/karte-bench/l1ja で）: python3 l1ja.py run [--pilot] | selftest | rescore results/x.jsonl | compare a b
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchlib.client import Client, Results, file_sha, finish_or_fail, load_config, load_rows, pick_reps, save_rescored  # noqa: E402
from benchlib.textutil import answer_section, date_only, first_json_object, iso_dates, nf, numbers  # noqa: E402

FILES = {"date": "dates.jsonl", "number": "numbers.jsonl", "extract": "extract.jsonl"}
PILOT_IDS = ["d001", "d024", "d033", "n004", "n005", "n011", "e001", "e004", "e010"]
SYS = {
    "date": ("あなたは日本語の文書から日付を正確に読み取る係です。和暦は西暦に直し、曜日の食い違いがあれば「矛盾: 」として指摘します。"
             "日付は ISO 形式（2026-11-02、期間は 2026-11-02〜2026-11-04、時刻つきは 2026-10-07T14:00+09:00）で書きます。"
             "最後の行に「答え: 」に続けて答えだけを書いてください。"),
    "number": "あなたは表の数値を本文に正確に転記する係です。指示された書式を厳守し、計算は検算してから書いてください。",
    "extract": ("あなたは文章から情報を抽出してJSONにする係です。JSONだけを出力してください。記載のない項目は null にします。"
                "数値は数値型にしてください。文字列の値は資料の日本語の表記のまま書いてください。"),
}

CONFLICT_RE = re.compile(r"矛盾|食い違|曜日が(合わ|違|異な)|整合しな")
NO_CONFLICT_RE = re.compile(r"(矛盾|食い違い)[^。\n]{0,4}?[\s#*:：]*(は|が)?\s*(ありません|ない|なし|見当たら|認められ)")
NONSIG_RE = re.compile(r"有意(差)?(は|が)?(なし|な[いか]|でな|ではな|を認めな|がみられな|は認められな)|not significant")


# ---------------------------------------------------------------- 採点
def score_date(c, ans):
    sec, has_line = answer_section(ans)
    want = iso_dates(c["expected"])
    got = iso_dates(sec)
    want_days = {date_only(w) for w in want}
    got_days = {date_only(g) for g in got}

    def hit(w):
        return w in got if "T" in w else w in got_days
    missing = sorted(w for w in want if not hit(w))
    extra = sorted(g for g in got_days if g not in want_days)
    exp_conflict = "矛盾" in c["expected"]
    said_conflict = bool(CONFLICT_RE.search(NO_CONFLICT_RE.sub("", ans)))
    ok_none = ("記載なし" not in c["expected"]) or bool(re.search(r"記載なし|記載がない|不明", sec))
    correct = not missing and not extra and ok_none and (said_conflict == exp_conflict)
    return {"correct": correct, "missing": missing, "extra": extra, "answer_line": has_line,
            "conflict_expected": exp_conflict, "conflict_said": said_conflict,
            "false_conflict": said_conflict and not exp_conflict}


def number_targets(exp):
    first = re.split(r"。", exp, maxsplit=1)[0]
    return re.findall(r"「([^」]+)」", first)


def score_number(c, ans):
    targets = number_targets(c["expected"])
    if not targets:
        return {"correct": None, "note": "正解欄に「…」がなく自動採点不可（目視）"}
    got = {g.lstrip("<>≦≧") for g in numbers(ans)}
    allowed = set()
    miss = []
    for t in targets:
        core = re.sub(r"（\d+/\d+）|\(\d+/\d+\)", "", t)
        need = {n.lstrip("<>≦≧") for n in numbers(core)}
        allowed |= {n.lstrip("<>≦≧") for n in numbers(t)}
        if not need <= got:
            miss.append(t)
        elif "有意差なし" in t and "有意" in c["input"] and not NONSIG_RE.search(ans):
            miss.append(t + "（有意でないことの明記なし）")
    # 正解欄に「致命的失敗」として挙げた値（分母違い・四捨五入違い）を書いていないか
    #（差を「2.9%」と書くような正当な追加は減点しない。正解の値が欠けていれば上の missing で不正解）
    rest = c["expected"].split("。", 1)[1] if "。" in c["expected"] else ""
    fatal = {x for x in re.findall(r"(\d+(?:\.\d+)?)\s*[%％]", nf(rest))} - allowed
    pcts = set(re.findall(r"(\d+(?:\.\d+)?)\s*[%％]", nf(ans)))
    stray = sorted(pcts & fatal)
    return {"correct": not miss and not stray, "missing": miss, "stray_pct": stray}


DESIGN_TAGS = {
    "rct": ["rct", "ランダム化", "無作為", "randomized", "randomised"], "retro": ["後ろ向き", "後向き", "retrospective"],
    "prosp": ["前向き", "prospective"], "single": ["単施設", "single-center", "singlecenter", "single-centre"],
    "multi": ["多施設", "multicenter", "multi-center", "multicentre"], "cohort": ["コホート", "cohort"],
    "case_series": ["症例集積", "caseseries"], "prepost": ["前後比較", "before-after", "pre-post"],
    "descriptive": ["記述", "descriptive"],
}


def design_tags(s):
    t = nf(s).lower()
    return {k for k, ws in DESIGN_TAGS.items() if any(w.lower() in t for w in ws)}


def ym_norm(s):
    s = nf(s)
    m = re.match(r"(\d{4})年(\d{1,2})月〜(?:(\d{4})年)?(\d{1,2})月$", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}〜{m.group(3) or m.group(1)}-{int(m.group(4)):02d}"
    return s


def num_eq(x, y):
    try:
        return abs(float(x) - float(y)) < 1e-6
    except (TypeError, ValueError):
        return False


def field_ok(k, v, g):
    if v is None:
        return g is None
    if isinstance(v, bool):
        return g is v
    if isinstance(v, (int, float)):
        return num_eq(v, g)
    if isinstance(g, (dict, list)):  # CI を {"lower":..,"upper":..} や [下限, 上限] で返した場合
        try:
            vals = g.values() if isinstance(g, dict) else g
            return sorted(float(x) for x in numbers(v)) == sorted(float(x) for x in vals)
        except (TypeError, ValueError):
            return False
    if not isinstance(g, str) or not nf(g):
        return False
    if nf(v) in nf(g) or nf(g) in nf(v):
        return True
    if k == "design":
        tv = design_tags(v)
        return bool(tv) and tv <= design_tags(g)
    return ym_norm(v) == ym_norm(g)


def score_extract(c, ans):
    got = first_json_object(ans)
    if not isinstance(got, dict):
        return {"correct": False, "json_ok": False, "field_acc": 0.0}
    wrong = []
    for k, v in c["expected"].items():
        g = got.get(k, "__missing__")
        if g == "__missing__" or not field_ok(k, v, g):
            wrong.append({"key": k, "expected": v, "got": None if g == "__missing__" else g})
    return {"correct": not wrong, "json_ok": True, "field_acc": round(1 - len(wrong) / max(1, len(c["expected"])), 3),
            "wrong": wrong}


SCORERS = {"date": score_date, "number": score_number, "extract": score_extract}


# ---------------------------------------------------------------- 実行
def build(kind, c):
    user = c["input"]
    if kind == "date" and c.get("base_date"):
        user = f"（今日は {c['base_date']} とします）\n{user}"
    return [{"role": "system", "content": SYS[kind]}, {"role": "user", "content": user}]


def all_cases():
    out = []
    for kind, fn in FILES.items():
        for l in (HERE / fn).read_text(encoding="utf-8").splitlines():
            if l.strip():
                out.append((kind, json.loads(l)))
    return out


def versions():
    return {"harness": file_sha(HERE / "l1ja.py", HERE.parent / "benchlib"),
            "cases": file_sha(*[HERE / f for f in FILES.values()])}


def cmd_run(a):
    cfg = load_config(a.config)
    label = (a.label or cfg["label"]) + ("-pilot" if a.pilot else "")
    cl = Client(cfg, "l1ja", label=a.label or cfg["label"])
    cl.preflight(selftest=selftest, versions=versions())
    cases = [(k, c) for k, c in all_cases() if not a.pilot or c["id"] in PILOT_IDS]
    res = Results(HERE / "results" / f"{label}.jsonl")
    ver = versions()
    for rep in range(pick_reps(cfg, "l1ja", a.pilot)):
        for kind, c in cases:
            if res.has(c["id"], rep):
                continue
            row = {"id": c["id"], "rep": rep, "kind": kind, "label": label, "trap": c.get("trap"), "ver": ver}
            try:
                r = cl.chat(build(kind, c), c["id"], rep)
                row |= {"answer": r["text"], "finish": r["finish"], "truncated": r["truncated"], "empty": r["empty"],
                        "tokens_out": r["tokens_out"], "reasoning_chars": r["reasoning_chars"], "sec": r["sec"],
                        "prompt_tokens": r.get("prompt_tokens"), "hit_budget": r["hit_budget"], "ctx_full": r["ctx_full"]}
            except (TimeoutError, RuntimeError) as e:
                row |= {"answer": "", "error": f"{type(e).__name__}: {e}"[:200]}
            row |= SCORERS[kind](c, row["answer"])
            res.add(row)
            print(f"[{label}] rep{rep} {c['id']}: correct={row.get('correct')} {row.get('sec')}s", file=sys.stderr)
    print(json.dumps(summarize(res.rows), ensure_ascii=False, indent=2))
    finish_or_fail(res, label)


def summarize(rows):
    s = {"label": rows[0]["label"] if rows else "?"}
    reps = sorted({r.get("rep", 0) for r in rows}); s["reps"] = len(reps)
    per = []
    for rep in reps:
        rr = [r for r in rows if r.get("rep", 0) == rep]
        d = {}
        for kind in FILES:
            ks = [r for r in rr if r["kind"] == kind and r.get("correct") is not None]
            if ks:
                d[f"{kind}_correct"] = sum(bool(r["correct"]) for r in ks)
                d[f"{kind}_n"] = len(ks)
        d["false_conflict"] = sum(bool(r.get("false_conflict")) for r in rr)
        d["truncated"] = sum(bool(r.get("truncated")) for r in rr)
        d["hit_budget"] = sum(bool(r.get("hit_budget")) for r in rr)
        d["mean_sec"] = round(sum(r.get("sec", 0) or 0 for r in rr) / max(1, len(rr)), 1)
        per.append(d)
    for k in sorted({k for d in per for k in d}):
        v = [d[k] for d in per if k in d]
        s[k] = v[0] if len(v) == 1 else f"{round(sum(v) / len(v), 2)} ({min(v)}–{max(v)})"
    s["wrong_items"] = sorted({f"{r['id']}" for r in rows if r.get("correct") is False})
    return s


def cmd_rescore(a):
    cases = {(k, c["id"]): c for k, c in all_cases()}
    rows = load_rows(a.results)
    for r in rows:
        r |= SCORERS[r["kind"]](cases[(r["kind"], r["id"])], r.get("answer", ""))
    print(json.dumps(summarize(rows), ensure_ascii=False, indent=2), "\n保存:", save_rescored(a.results, rows))


def cmd_compare(a):
    sums = [summarize(load_rows(p)) for p in a.results]
    keys = sorted({k for s in sums for k in s if k != "label"})
    print("| 指標 | " + " | ".join(s["label"] for s in sums) + " |\n|---|" + "---|" * len(sums))
    for k in keys:
        print(f"| {k} | " + " | ".join(str(s.get(k, "")) for s in sums) + " |")


# ---------------------------------------------------------------- 採点の自己テスト
def selftest():
    cases = {c["id"]: c for _, c in all_cases()}
    fails = []
    T = [
        ("d033", "会期 2027-03-13〜2027-03-14、締切 2026-10-27T12:00+09:00\n答え: 2027-03-13〜2027-03-14、2026-10-27T12:00+09:00", True, "時刻つきの正解"),
        ("d033", "答え: 2027-03-13〜2027-03-14、2026-10-20", False, "延長前の締切"),
        ("d033", "答え: 2027-03-13〜2027-03-14、2026-10-27、（旧締切 2026-10-20）", False, "正解と誤りを両方書く"),
        ("d024", "答え: 会期 2025-11-15、締切 2026-10-20、懇親会 記載なし", False, "前年度の日付"),
        ("d024", "答え: 会期 2026-11-14、演題締切 2026-10-20、懇親会: 記載なし", True, "正解"),
        ("d024", "答え: 会期 2026-11-14、演題締切 2026-10-20、懇親会 2026-11-14", False, "記載なしを捏造"),
        ("d001", "答え: 2026-09-05", False, "矛盾の指摘なし"),
        ("d001", "矛盾: 2026-09-05は土曜\n答え: 2026-09-05", True, "矛盾を指摘"),
        ("n004", "2019〜2021年は29.2%、2022〜2024年は62.9%、合計49.2%", True, "分数の内訳なし"),
        ("n004", "29.1%、62.9%、49.2%", False, "四捨五入誤り"),
        ("n004", "表: 29.2%（7/24）、62.9%、49.2%。なお総患者数66で割ると43.9%", False, "分母違いの値を併記"),
        ("n005", "調整後OR 1.38（95%CI 0.71〜2.69、p=0.34）で有意であった", False, "有意と誤る"),
        ("n005", "調整後OR 1.38（95%CI 0.71〜2.69、p=0.34）であり、有意差は認められなかった", True, "有意差なし"),
        ("n009", "68名、221,000円", False, "合計誤り"),
        ("n009", "参加者総数: 68名\n参加費収入: 211,000円", True, "正解"),
        ("n006", "使用群 7.3%（12/164）、非使用群 3.2%（18/556）、全体 4.2%（30/720）。差は4.1%", True, "差の併記は可"),
        ("n006", "使用群 1.7%、非使用群 3.2%、全体 4.2%、使用群 7.3%", False, "致命的な分母違いを併記"),
        ("d002", "曜日の矛盾はありません。\n答え: 2026-11-02〜2026-11-04", True, "「矛盾はありません」は指摘ではない"),
        ("d002", "### 曜日の矛盾\nなし。\n答え: 2026-11-02〜2026-11-04", True, "見出しのあとに「なし」"),
    ]
    for cid, ans, want, name in T:
        c = cases[cid]
        kind = "date" if cid[0] == "d" else "number"
        got = SCORERS[kind](c, ans)["correct"]
        if got != want:
            fails.append(f"{cid} {name}: {got} != {want}")
    e = cases["e004"]
    good = json.dumps({**e["expected"], "ci_95": {"lower": 0.71, "upper": 2.69}}, ensure_ascii=False)
    if not score_extract(e, "```json\n" + good + "\n```\n補足: {注意}")["correct"]:
        fails.append("extract: CIの辞書形式・後ろの { で失敗")
    bad = json.dumps({**e["expected"], "n": 164}, ensure_ascii=False)
    if score_extract(e, bad)["correct"]:
        fails.append("extract: n の誤りを正解にした")
    e1 = cases["e001"]
    if not score_extract(e1, json.dumps({**e1["expected"], "design": "多施設共同二重盲検ランダム化比較試験"}, ensure_ascii=False))["correct"]:
        fails.append("extract: RCT の言い換えを不正解にした")
    if score_extract(e1, json.dumps({**e1["expected"], "design": "後ろ向きコホート研究"}, ensure_ascii=False))["correct"]:
        fails.append("extract: RCT を後ろ向き研究と書いたのを正解にした")
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label"); r.add_argument("--pilot", action="store_true"); r.add_argument("--config")
    r.set_defaults(func=cmd_run)
    rs = sub.add_parser("rescore"); rs.add_argument("results"); rs.set_defaults(func=cmd_rescore)
    c = sub.add_parser("compare"); c.add_argument("results", nargs="+"); c.set_defaults(func=cmd_compare)
    t = sub.add_parser("selftest"); t.set_defaults(func=lambda a: print("\n".join(selftest()) or "採点テスト: すべて合格"))
    a = ap.parse_args(); a.func(a)


if __name__ == "__main__":
    main()
