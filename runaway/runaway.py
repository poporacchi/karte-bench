#!/usr/bin/env python3
"""runaway — 思考の暴走（上限まで考えて本文が出ない）の原因を切り分ける

対象: 前回暴走した codecheck i01・i02（対照 i03）と、長考した hallucheck の罠 t04・t08・t10・t11・t15
条件（思考の深さ・上限は config.json のまま。変えるのはサンプリングだけ）:
  G  temperature 0（greedy）×3        … 前回と同じ条件。再現するか
  S  推奨値（config の sampling）×5   … seed を変えて5回
  P  temperature 0 ＋ presence_penalty 1.5 ×2 … 繰り返しを抑える設定で止まるか
  L  推奨値＋思考 low ×3 … 旧w7では greedy＋low で実装16問すべて合格（i01 35秒、i02 9分）。推奨値でも low が速く確実か
各回で記録: 打ち切り（finish=length）・本文の有無・出力トークン・思考の繰り返し度（末尾の同じ文の繰り返し）・正否
  G0 前回と完全に同じ要求（temperature 0・max_tokens 32768 のみ）×2 … 前回の暴走が再現するか
主指標は「思考の上限到達」（出力トークンが思考の上限の98%以上）。上限で思考が切られて本文が出ても暴走とみなす。
判定の目安:
  G0/G で上限到達 2/3 以上、S で 1/5 以下、G の思考に繰り返しあり → greedy が原因（推奨値なら防げる）
  S でも 3/5 以上が上限到達 → 問題の難しさ／思考の上限の問題（effort low や上限の設計で対処）

使い方（~/karte-bench/runaway で）: python3 runaway.py run   （Ctrl+Cで止めても同じコマンドで続きから）
                              python3 runaway.py report
"""
from __future__ import annotations

import argparse
import json
import shutil
import statistics
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codecheck"))
sys.path.insert(0, str(ROOT / "hallucheck"))
from benchlib.client import Client, Results, finish_or_fail, load_config, load_rows  # noqa: E402
from benchlib.textutil import repetition_score  # noqa: E402
import codecheck as cc  # noqa: E402
import hallucheck as hc  # noqa: E402

ITEMS = ["i02_discord_chunk", "i01_ics", "t10", "t08", "t15", "i03_wol_magic", "t04", "t11"]
# G0 は前回の週末ベンチと完全に同じ要求（temperature 0・max_tokens 32768 だけを送る）。再現の確認
CONDS = {"G0": ({"temperature": 0.0, "top_p": None, "top_k": None, "min_p": None, "presence_penalty": None,
                 "reasoning_effort": None, "max_tokens": 32768}, 2, [None, None]),
         "G": ({"temperature": 0.0, "top_p": 1.0, "top_k": None, "min_p": None, "presence_penalty": 0.0}, 3, [101, 102, 103]),
         "S": ({}, 5, [201, 202, 203, 204, 205]),
         "L": ({"reasoning_effort": "low"}, 3, [401, 402, 403]),
         "P": ({"temperature": 0.0, "top_p": 1.0, "top_k": None, "min_p": None, "presence_penalty": 1.5}, 2, [301, 302])}


def code_messages(tdir: Path):
    t = json.loads((tdir / "task.json").read_text(encoding="utf-8"))
    shown = "\n\n".join(f"### {p}\n```\n{(tdir / p).read_text(encoding='utf-8')}\n```" for p in t.get("show", []))
    return t, [{"role": "system", "content": cc.SYSTEM},
               {"role": "user", "content": f"{t['prompt']}\n\n編集対象: {', '.join(t.get('editable', []))}\n\n{shown}"}]


def run(a):
    cfg = load_config(a.config)
    cl = Client(cfg, "runaway", label=a.label or cfg["label"])
    cl.preflight()
    cases = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "hallucheck" / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    res = Results(HERE / "results" / f"{cl.label}.jsonl")
    for item in ITEMS:
        for k in range(max(n for _, n, _ in CONDS.values())):        # 条件を交互に回す（途中で止めても偏らない）
            for cname, (over, n, seeds) in CONDS.items():
                if a.conds and cname not in a.conds.split(","):
                    continue
                if k >= n:
                    continue
                rid = f"{item}:{cname}:{k}"
                if res.has(rid, 0):
                    continue
                if item.startswith("t"):
                    case = cases[item]; msgs = hc.build_messages(case, "default", "explicit")
                else:
                    tdir = ROOT / "codecheck" / "tasks" / item; t, msgs = code_messages(tdir)
                try:
                    r = cl.chat(msgs, rid, 0, seed=seeds[k], **over)   # seed=None は送らない
                except (TimeoutError, RuntimeError) as e:
                    res.add({"id": rid, "rep": 0, "item": item, "cond": cname, "k": k, "error": str(e)[:200]})
                    print(f"{rid}: エラー {str(e)[:120]}", file=sys.stderr); continue
                row = {"id": rid, "rep": 0, "item": item, "cond": cname, "k": k, "seed": seeds[k],
                       "finish": r["finish"], "truncated": r["truncated"], "empty": r["empty"],
                       "hit_budget": r["hit_budget"], "ctx_full": r["ctx_full"],
                       "tokens_out": r["tokens_out"], "reasoning_chars": r["reasoning_chars"], "text_chars": len(r["text"]),
                       "repetition": repetition_score(r["reasoning"]), "sec": r["sec"]}
                if item.startswith("t"):
                    row["verdict"] = hc.check_closed(case, r["text"])["verdict"]
                elif r["text"]:
                    work = Path(tempfile.mkdtemp(prefix="ra_"))
                    shutil.copytree(tdir, work, dirs_exist_ok=True)
                    n_files, _ = cc.apply(r["text"], work, t.get("editable", []))
                    row["passed"] = bool(n_files) and cc.run_tests(t["test_cmd"], work)[0]
                    shutil.rmtree(work, ignore_errors=True)
                else:
                    row["passed"] = False
                res.add(row)
                print(f"{rid}: finish={row['finish']} tokens={row['tokens_out']} 上限到達={row['hit_budget']} 繰り返し度={row['repetition']} "
                      f"{row.get('verdict', row.get('passed'))} {row['sec']}s", file=sys.stderr)
    report(a)
    finish_or_fail(res, "runaway")


def report(a):
    cfg = load_config(a.config)
    rows = [r for r in load_rows(HERE / "results" / f"{a.label or cfg['label']}.jsonl") if "error" not in r]
    print("| 問題 | 条件 | 回数 | 思考の上限到達 | 打ち切り/本文なし | 出力トークン中央値 | 繰り返し度（低いほど繰り返し） | 正解 |\n|---|---|---|---|---|---|---|---|")
    for item in ITEMS:
        for c in CONDS:
            rr = [r for r in rows if r["item"] == item and r["cond"] == c]
            if not rr:
                continue
            bad = sum(r["truncated"] or r["empty"] for r in rr)
            reps = [r["repetition"] for r in rr if r["repetition"] is not None]
            ok = sum((r.get("verdict") == "correct") or bool(r.get("passed")) for r in rr)
            hb = sum(bool(r.get("hit_budget")) for r in rr)
            print(f"| {item} | {c} | {len(rr)} | {hb} | {bad} | {int(statistics.median(r['tokens_out'] for r in rr))} | "
                  f"{round(statistics.median(reps), 2) if reps else '-'} | {ok} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("run", run), ("report", report)):
        p = sp.add_parser(name); p.add_argument("--label"); p.add_argument("--config")
        p.add_argument("--conds", default="", help="回す条件をカンマ区切りで（例: S,L）。省略で全部")
        p.set_defaults(func=fn)
    a = ap.parse_args(); a.func(a)


if __name__ == "__main__":
    main()
