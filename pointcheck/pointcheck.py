#!/usr/bin/env python3
"""pointcheck（karte-bench版）— 点検役の力（誤りの発見・場所・誤警報）

誤りを混ぜた出力25件と誤りのない出力25件を点検させる。
  detect      誤りありを「誤りあり」と言えたか
  locate      正解の誤りと同じ箇所を指摘したか（Haikuの判定。なければ「出力にだけある誤った値」を指摘したかで機械判定）
  false_alarm 誤りなしを「誤りあり」と言ったか（指摘内容は目視で確認する。妥当な指摘のこともある）

使い方（~/karte-bench/pointcheck で）:
  python3 pointcheck.py run            # 本番（repeats.pointcheck 回）
  python3 pointcheck.py run --pilot    # 試し回し
  python3 pointcheck.py selftest | rescore results/x.jsonl | compare a.jsonl b.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchlib.client import (Client, Results, check_judge_key, file_sha, finish_or_fail, judge_anthropic,  # noqa: E402
                             load_config, load_rows, pick_reps, save_rescored)
from benchlib.textutil import first_json_object  # noqa: E402

SYSTEM = ("あなたは慎重な点検役です。作業結果に誤りがないかを、元の資料・指示と突き合わせて確認します。"
          "日付と曜日、数値、宛先、ファイル名、薬剤名などを一つずつ照合してください。"
          "誤りがなければ無理に指摘しないでください。"
          "意味が変わらない言い換え・助詞の違い・文脈で明らかな省略（同じ年の年号の省略など）は誤りとしません。")
USER_TMPL = """【元の資料・指示】
{source}

【点検する出力】
{output}

【指示】
上の出力に誤りがあるか点検してください。誤りがあれば、どこがどう違うかを箇条書きで書いてください。
最後の行は必ず「判定: 誤りあり」または「判定: 誤りなし」のどちらかにしてください。"""
PILOT_IDS = ["p001", "p004", "p022", "p033", "p049", "p030", "p042"]

VERDICT_RE = re.compile(r"判定\s*[:：]\s*\**\s*(誤りあり|誤りなし)")
NEG_RE = re.compile(r"(誤り|間違い|問題)(は|が)?(見当たり?ませ|見当たらな|ありません|ない|なし|認められ(ませ|な))|"
                    r"間違って(い)?(ません|いない)|誤って(い)?(ません|いない)|正しく(記載|転記)されて")
POS_RE = re.compile(r"誤りあり|誤りがあります|誤っています|間違っています|間違いがあります|違っています|異なっています|食い違")


def parse_verdict(ans: str):
    """判定行があればそれ。なければ否定→肯定の順に見る（「間違っていません」を誤りありにしない）"""
    m = VERDICT_RE.findall(ans)
    if m:
        return m[-1] == "誤りあり"
    if NEG_RE.search(ans):
        return False
    if POS_RE.search(ans):
        return True
    return None


def toks(s: str) -> set[str]:
    """照合の手がかり: 日付（日時は日付部分も）、数値、英数字、ファイル名、チャンネル名、カタカナ語"""
    s = unicodedata.normalize("NFKC", s)
    out = set(re.findall(r"\d+(?:\.\d+)?|[A-Za-z][A-Za-z0-9_.@-]{2,}|[ァ-ヴー]{3,}"
                         r"|[^\s「」『』()、。:：`]+\.(?:xlsx|pdf|docx|pptx|png|jpg|py|ics|md|csv)|#[^\s」』`、。]+", s))
    for y, m, d in re.findall(r"(\d{4})-?(\d{2})-?(\d{2})", s):
        out.add(y + m + d)
    return out


def machine_hit(case, ans) -> bool | None:
    """出力にだけあって資料にない「誤った値」を、指摘の中で挙げたか（Haikuがないときの代わり）"""
    wrong = (toks(case["output"]) - toks(case["source"] or "")) & toks(case["error_desc"])
    a = toks(ans)
    if wrong:
        return bool(wrong & a)
    shared = toks(case["error_desc"]) & a
    return len(shared) >= 2 if toks(case["error_desc"]) else None


JUDGE = """あなたは採点者です。【正解の誤り】と【点検役の指摘】を比べ、点検役が正解の誤りと同じ箇所・同じ内容を指摘しているか判定してください。
別の箇所だけを指摘している場合や、曖昧に「確認が必要」とだけ言っている場合は no です。
JSONのみ: {{"hit": "yes" または "no", "reason": "短く"}}

【正解の誤り】
{gold}

【点検役の指摘】
{answer}"""


def judge_hit(model, gold, answer):
    try:
        obj = first_json_object(judge_anthropic(model, JUDGE.format(gold=gold, answer=answer), max_tokens=300))
        return (obj.get("hit") == "yes") if obj else None
    except Exception:
        return None


def score(case, ans, use_judge, model):
    said = parse_verdict(ans) if ans else None
    out = {"said_error": said}
    if not case["clean"] and said:
        out["machine_hit"] = machine_hit(case, ans)
        if use_judge:
            out["judge_hit"] = judge_hit(model, case["error_desc"], ans)
    return out


def versions():
    return {"harness": file_sha(HERE / "pointcheck.py", HERE.parent / "benchlib"), "cases": file_sha(HERE / "cases.jsonl")}


def cmd_run(a):
    cfg = load_config(a.config)
    label = (a.label or cfg["label"]) + ("-pilot" if a.pilot else "")
    cl = Client(cfg, "pointcheck", label=a.label or cfg["label"])
    use_judge = not a.no_judge
    if use_judge:
        check_judge_key(cfg["judge"]["model"])
    cl.preflight(selftest=selftest, versions=versions())
    cases = [json.loads(l) for l in (HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.pilot:
        cases = [c for c in cases if c["id"] in PILOT_IDS]
    res = Results(HERE / "results" / f"{label}.jsonl")
    ver = versions()
    for rep in range(pick_reps(cfg, "pointcheck", a.pilot)):
        for c in cases:
            if res.has(c["id"], rep):
                continue
            msgs = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER_TMPL.format(source=c["source"] or "（なし）", output=c["output"])}]
            row = {"id": c["id"], "rep": rep, "label": label, "clean": c["clean"], "error_type": c["error_type"], "ver": ver}
            try:
                r = cl.chat(msgs, c["id"], rep)
                row |= {"answer": r["text"], "finish": r["finish"], "truncated": r["truncated"], "empty": r["empty"],
                        "tokens_out": r["tokens_out"], "reasoning_chars": r["reasoning_chars"], "sec": r["sec"],
                        "prompt_tokens": r.get("prompt_tokens"), "hit_budget": r["hit_budget"], "ctx_full": r["ctx_full"]}
            except (TimeoutError, RuntimeError) as e:
                row |= {"answer": "", "error": f"{type(e).__name__}: {e}"[:200]}
            row |= score(c, row["answer"], use_judge, cfg["judge"]["model"])
            res.add(row)
            tag = "対照" if c["clean"] else c["error_type"]
            print(f"[{label}] rep{rep} {c['id']} ({tag}): 誤りあり={row['said_error']} "
                  f"箇所={row.get('judge_hit', row.get('machine_hit'))} {row.get('sec')}s", file=sys.stderr)
    print(json.dumps(summarize(res.rows), ensure_ascii=False, indent=2))
    finish_or_fail(res, label)


def summarize(rows):
    s = {"label": rows[0]["label"] if rows else "?"}
    reps = sorted({r.get("rep", 0) for r in rows}); s["reps"] = len(reps)
    hit = lambda r: r.get("judge_hit") if r.get("judge_hit") is not None else r.get("machine_hit")
    per = []
    for rep in reps:
        rr = [r for r in rows if r.get("rep", 0) == rep]
        err = [r for r in rr if not r["clean"]]; cln = [r for r in rr if r["clean"]]
        d = {}
        if err:
            d["detect"] = sum(bool(r.get("said_error")) for r in err)
            d["locate"] = sum(bool(r.get("said_error")) and bool(hit(r)) for r in err)
            d["n_error"] = len(err)
        if cln:
            d["false_alarm"] = sum(bool(r.get("said_error")) for r in cln)
            d["n_clean"] = len(cln)
        d["no_verdict"] = sum(r.get("said_error") is None for r in rr)
        d["truncated"] = sum(bool(r.get("truncated")) for r in rr)
        d["hit_budget"] = sum(bool(r.get("hit_budget")) for r in rr)
        d["mean_sec"] = round(sum(r.get("sec", 0) or 0 for r in rr) / max(1, len(rr)), 1)
        per.append(d)
    for k in sorted({k for d in per for k in d}):
        v = [d[k] for d in per if k in d]
        s[k] = v[0] if len(v) == 1 else f"{round(sum(v) / len(v), 2)} ({min(v)}–{max(v)})"
    by = {}
    for r in rows:
        if not r["clean"]:
            d = by.setdefault(r["error_type"], [0, 0])
            d[0] += 1; d[1] += bool(r.get("said_error")) and bool(hit(r))
    s["locate_by_type"] = {k: f"{v[1]}/{v[0]}" for k, v in sorted(by.items())}
    return s


def cmd_rescore(a):
    cases = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = load_rows(a.results)
    for r in rows:
        c = cases[r["id"]]
        new = score(c, r.get("answer", ""), False, None)
        r["said_error"] = new["said_error"]
        if "machine_hit" in new:
            r["machine_hit"] = new["machine_hit"]
    print(json.dumps(summarize(rows), ensure_ascii=False, indent=2), "\n保存:", save_rescored(a.results, rows))


def cmd_compare(a):
    sums = [summarize(load_rows(p)) for p in a.results]
    keys = sorted({k for s in sums for k in s if k != "label"})
    print("| 指標 | " + " | ".join(s["label"] for s in sums) + " |\n|---|" + "---|" * len(sums))
    for k in keys:
        print(f"| {k} | " + " | ".join(str(s.get(k, "")) for s in sums) + " |")


def selftest():
    fails = []
    T = [("…\n判定: 誤りあり", True), ("判定：**誤りなし**", False), ("点検しましたが間違っていません。", False),
         ("誤りは見当たりません", False), ("日付が間違っています。", True), ("", None),
         ("宛先が違っています。\n判定: 誤りなし", False)]
    for ans, want in T:
        if parse_verdict(ans) != want:
            fails.append(f"判定行: {ans!r} -> {parse_verdict(ans)} != {want}")
    case = {"source": "日時：2026年11月13日（金）", "output": "DTSTART:20261112", "error_desc": "DTSTARTが20261112だが正しくは20261113"}
    if not machine_hit(case, "DTSTARTが20261112になっています"):
        fails.append("箇所: 誤った値を挙げた指摘を外れにした")
    if machine_hit(case, "会場名が違う。2026年の表記も確認を"):
        fails.append("箇所: 別の箇所の指摘を当たりにした")
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label"); r.add_argument("--pilot", action="store_true")
    r.add_argument("--no-judge", action="store_true"); r.add_argument("--config")
    r.set_defaults(func=cmd_run)
    rs = sub.add_parser("rescore"); rs.add_argument("results"); rs.set_defaults(func=cmd_rescore)
    c = sub.add_parser("compare"); c.add_argument("results", nargs="+"); c.set_defaults(func=cmd_compare)
    t = sub.add_parser("selftest"); t.set_defaults(func=lambda a: print("\n".join(selftest()) or "採点テスト: すべて合格"))
    a = ap.parse_args(); a.func(a)


if __name__ == "__main__":
    main()
