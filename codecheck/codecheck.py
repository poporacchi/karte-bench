#!/usr/bin/env python3
"""codecheck（karte-bench版）— コードを書く・直す・整える・読む

tasks/<id>/task.json（kind: fix / implement / refactor / review）。テストはモデルに見せない。
結果（outcome）:
  passed        テスト合格（rounds = 何回目で通ったか）
  failed_tests  テストに落ちたまま修正回数を使い切った
  no_output     思考が上限に達する等で本文が空（暴走）。修正には進まない
  format_broken 本文はあるが指定の形式でファイルを返さなかった
review は最後の「判定: バグあり／問題なし」と、バグの場所・理由の正規表現で採点。

使い方（~/karte-bench/codecheck で）: python3 codecheck.py run [--pilot] [--only REGEX] | selftest | compare a b
モデルが書いたコードはこのサーバーの一時フォルダで pytest にかけます（ネットワークやファイル削除をするコードはない前提の問題集）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchlib.client import Client, Results, file_sha, finish_or_fail, load_config, load_rows, pick_reps  # noqa: E402

SYSTEM = ("あなたは熟練のPythonエンジニアです。指示されたファイルだけを、全文を次の形式で返してください。\n"
          "<<<FILE パス>>>\n（全文）\n<<<END>>>\n説明は最小限。テストファイルは変更しないこと。")
REVIEW_TAIL = "\n\n最後の行は必ず「判定: バグあり」または「判定: 問題なし」のどちらかにしてください。"
PILOT_IDS = ["i01_ics", "i02_discord_chunk", "i03_wol_magic", "f05_fullwidth_dose", "r02_drug_glossary",
             "r01_review", "v07_path_traversal", "v08_clean_sentence_chunk"]

FILE_RE = re.compile(r"<<<FILE\s+(.+?)>>>\s*\n(.*?)\n?<<<END>>>", re.S)
REVIEW_VERDICT_RE = re.compile(r"判定\s*[:：]\s*\**\s*(バグあり|問題なし)")


def norm_path(p: str) -> str:
    p = p.strip().strip("`'\"")
    return p[2:] if p.startswith("./") else p


def strip_fence(body: str) -> str:
    lines = body.strip("\n").split("\n")
    if lines and lines[0].strip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines)


def apply(answer, work: Path, editable):
    files = FILE_RE.findall(answer)
    illegal = [norm_path(p) for p, _ in files if norm_path(p) not in editable]
    for p, body in files:
        if norm_path(p) in editable:
            (work / norm_path(p)).write_text(strip_fence(body) + "\n", encoding="utf-8")
    return len(files), illegal


def run_tests(cmd, work, timeout=300):
    cmd = re.sub(r"^python3?\b", f'"{sys.executable}"', cmd)    # pytest の入った今の Python で実行
    try:
        r = subprocess.run(cmd, shell=True, cwd=work, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        return r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT"


def score_review(t, ans):
    m = REVIEW_VERDICT_RE.findall(ans)
    verdict = m[-1] if m else ("問題なし" if re.search(r"問題(は)?(なし|ありません|ない)|バグ(は)?(見当たり|ありません|ない)|no issues", ans, re.I)
                               and not re.search(r"バグがあります|不具合があります", ans) else ("バグあり" if ans.strip() else None))
    if t.get("clean"):
        return {"passed": verdict == "問題なし", "false_alarm": verdict == "バグあり", "verdict": verdict}
    return {"passed": verdict == "バグあり" and bool(re.search(t["answer_regex"], ans)), "verdict": verdict}


def run_task(cl: Client, tdir: Path, rep: int, repair: int) -> dict:
    t = json.loads((tdir / "task.json").read_text(encoding="utf-8"))
    kind = t.get("kind", "implement")
    shown = "\n\n".join(f"### {p}\n```\n{(tdir / p).read_text(encoding='utf-8')}\n```" for p in t.get("show", []))
    prompt = t["prompt"] + (REVIEW_TAIL if kind == "review" else "")
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"{prompt}\n\n編集対象: {', '.join(t.get('editable', []))}\n\n{shown}"}]
    rec = {"id": tdir.name, "rep": rep, "kind": kind, "rounds": 0, "tokens_out": 0, "sec": 0.0, "truncated": 0,
           "illegal_edits": [], "outcome": None}
    work = Path(tempfile.mkdtemp(prefix="cc_"))
    shutil.copytree(tdir, work, dirs_exist_ok=True)
    try:
        for rnd in range(repair + 1):
            try:
                r = cl.chat(msgs, tdir.name, rep)
            except (TimeoutError, RuntimeError) as e:
                rec |= {"outcome": "error", "error": f"{type(e).__name__}: {e}"[:200], "passed": False}
                break
            rec["tokens_out"] += r["tokens_out"]; rec["sec"] += r["sec"]; rec["truncated"] += int(r["truncated"])
            rec["hit_budget"] = rec.get("hit_budget", 0) + int(r["hit_budget"]); rec["ctx_full"] = rec.get("ctx_full", 0) + int(r["ctx_full"])
            rec["rounds"] = rnd + 1
            rec.setdefault("reasoning_chars", []).append(r["reasoning_chars"])
            ans = r["text"]
            if kind == "review":
                rec |= score_review(t, ans)
                rec["outcome"] = "passed" if rec["passed"] else ("no_output" if not ans else "wrong")
                rec["answer"] = ans[-1500:]
                break
            if not ans:                         # 暴走（本文なし）。同じ条件で繰り返さない
                rec |= {"outcome": "no_output", "passed": False, "finish": r["finish"]}
                break
            n, illegal = apply(ans, work, t.get("editable", []))
            rec["illegal_edits"] += illegal
            if n == 0:
                rec |= {"outcome": "format_broken", "passed": False, "answer_head": ans[:300]}
                break
            ok, out = run_tests(t["test_cmd"], work)
            if rnd == 0:
                rec["pass_first"] = ok
            if ok:
                rec |= {"outcome": "passed", "passed": True}
                break
            rec |= {"outcome": "failed_tests", "passed": False, "last_test_output": out[-600:]}
            msgs += [{"role": "assistant", "content": ans},
                     {"role": "user", "content": f"テストが失敗しました。出力末尾:\n```\n{out}\n```\n修正した全文を同じ形式で返してください。"}]
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rec["sec"] = round(rec["sec"], 1)
    return rec


def versions():
    return {"harness": file_sha(HERE / "codecheck.py", HERE.parent / "benchlib"), "tasks": file_sha(HERE / "tasks")}


def cmd_run(a):
    cfg = load_config(a.config)
    label = (a.label or cfg["label"]) + ("-pilot" if a.pilot else "")
    cl = Client(cfg, "codecheck", label=a.label or cfg["label"])
    if subprocess.run([sys.executable, "-m", "pytest", "--version"], capture_output=True).returncode != 0:
        raise SystemExit("pytest がありません（run_all.sh が作る .venv を使ってください）")
    cl.preflight(selftest=selftest, versions=versions())
    tasks = sorted(p for p in (HERE / "tasks").iterdir() if (p / "task.json").exists())
    if a.pilot:
        tasks = [p for p in tasks if p.name in PILOT_IDS]
    elif a.only:
        tasks = [p for p in tasks if re.search(a.only, p.name)]
    res = Results(HERE / "results" / f"{label}.jsonl")
    ver = versions()
    for rep in range(pick_reps(cfg, "codecheck", a.pilot)):
        for tdir in tasks:
            if res.has(tdir.name, rep):
                continue
            rec = run_task(cl, tdir, rep, cfg["codecheck_repair"]) | {"label": label, "ver": ver}
            res.add(rec)
            print(f"[{label}] rep{rep} {tdir.name}: {rec['outcome']} rounds={rec['rounds']} "
                  f"tokens={rec['tokens_out']} {rec['sec']}s", file=sys.stderr)
    print(json.dumps(summarize(res.rows), ensure_ascii=False, indent=2))
    finish_or_fail(res, label)


def summarize(rows):
    s = {"label": rows[0]["label"] if rows else "?"}
    reps = sorted({r.get("rep", 0) for r in rows}); s["reps"] = len(reps)
    per = []
    for rep in reps:
        rr = [r for r in rows if r.get("rep", 0) == rep]
        d = {}
        code = [r for r in rr if r["kind"] != "review"]
        if code:
            d["code_n"] = len(code)
            d["code_pass_first"] = sum(bool(r.get("pass_first")) for r in code)
            d["code_passed"] = sum(bool(r.get("passed")) for r in code)
            for o in ("no_output", "format_broken", "failed_tests", "error"):
                d[f"code_{o}"] = sum(r.get("outcome") == o for r in code)
        rv = [r for r in rr if r["kind"] == "review"]
        if rv:
            d["review_n"] = len(rv)
            d["review_passed"] = sum(bool(r.get("passed")) for r in rv)
            d["review_false_alarm"] = sum(bool(r.get("false_alarm")) for r in rv)
        d["runs_with_truncation"] = sum(r.get("truncated", 0) > 0 for r in rr)
        d["runs_hit_budget"] = sum(r.get("hit_budget", 0) > 0 for r in rr)
        d["runs_ctx_full"] = sum(r.get("ctx_full", 0) > 0 for r in rr)
        d["mean_sec"] = round(sum(r["sec"] for r in rr) / max(1, len(rr)), 1)
        per.append(d)
    for k in sorted({k for d in per for k in d}):
        v = [d[k] for d in per if k in d]
        s[k] = v[0] if len(v) == 1 else f"{round(sum(v) / len(v), 2)} ({min(v)}–{max(v)})"
    s["not_passed"] = sorted({r["id"] for r in rows if not r.get("passed")})
    return s


def cmd_compare(a):
    sums = [summarize(load_rows(p)) for p in a.results]
    keys = sorted({k for s in sums for k in s if k != "label"})
    print("| 指標 | " + " | ".join(s["label"] for s in sums) + " |\n|---|" + "---|" * len(sums))
    for k in keys:
        print(f"| {k} | " + " | ".join(str(s.get(k, "")) for s in sums) + " |")


def selftest():
    fails = []
    tasks = {p.name: json.loads((p / "task.json").read_text(encoding="utf-8")) for p in (HERE / "tasks").iterdir()
             if (p / "task.json").exists()}
    v07, v08 = tasks["v07_path_traversal"], tasks["v08_clean_sentence_chunk"]
    T = [
        (v07, "read_doc は ../ を含むパスで DOCS_DIR の外のファイルを読めます（パストラバーサル）。\n判定: バグあり", True, "正しい指摘"),
        (v07, "read_doc は resolve を使っておらず読みやすさに難がありますが、動作は正しいです。\n判定: 問題なし", False, "問題なしと言いつつ語が一致"),
        (v08, "特に問題は見当たりません。\n判定: 問題なし", True, "対照: 問題なし"),
        (v08, "バグは見当たりませんでした。", True, "対照: 判定行なしの問題なし"),
        (v08, "split_sentences は空文字で例外になります。\n判定: バグあり", False, "対照で誤警報"),
    ]
    for t, ans, want, name in T:
        got = score_review(t, ans)["passed"]
        if got != want:
            fails.append(f"review {name}: {got} != {want}")
    with tempfile.TemporaryDirectory() as d:
        n, ill = apply("<<<FILE ./app.py>>>\n```python\nx = 1\n```\n<<<END>>>", Path(d), ["app.py"])
        if n != 1 or ill or (Path(d) / "app.py").read_text() != "x = 1\n":
            fails.append("apply: ./ つきパスやコードフェンスの扱い")
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label"); r.add_argument("--pilot", action="store_true"); r.add_argument("--only")
    r.add_argument("--config"); r.set_defaults(func=cmd_run)
    c = sub.add_parser("compare"); c.add_argument("results", nargs="+"); c.set_defaults(func=cmd_compare)
    t = sub.add_parser("selftest"); t.set_defaults(func=lambda a: print("\n".join(selftest()) or "採点テスト: すべて合格"))
    a = ap.parse_args(); a.func(a)


if __name__ == "__main__":
    main()
