#!/usr/bin/env python3
"""speedcheck（karte-bench版）— prefill / decode / キャッシュヒット率

本番（OpenClaw）に近い条件で測る: config.json のサンプリング・思考あり、ストリーミング。各測定3回の中央値。
  prefill   約4k/13k/25k/48k（文脈長が許せば95k）を毎回先頭を変えて読ませ、最初の1トークンまでの時間から tok/s
  decode    書き写し・コード・文章の3種（文脈なし）＋ 文章を前置き20k・40kの後ろで（長い会話の途中の速さ）
  cache     a 同じ依頼2回 / b 共通の前置き20k＋別の質問×3 / c エージェント風6往復 / d A→B→A
使い方（~/karte-bench/speedcheck で）: python3 speedcheck.py run [--quick] | compare results/a.json results/b.json
他のベンチと同時に走らせない（Strataは1件ずつ処理）。
"""
import argparse, json, random, statistics, sys, time, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchlib.client import Client, ConnectionLost, file_sha, load_config  # noqa: E402

# ---------------------------------------------------------------- 文章の材料
WORDS = ("認知 機能 評価 外来 予約 会議 資料 報告 確認 連絡 調整 予定 記録 方針 検査 結果 説明 同意 "
         "地域 連携 病棟 研究 計画 解析 発表 準備 締切 提出 修正 追加 削除 整理 共有 保存 検索 "
         "system model token cache memory server client request response latency throughput "
         "network storage update config option default value number string list table").split()

RATIO = [1.0]   # 実測のトークン数 ÷ 目標（最初に1回測って補正する）


def filler(n_tokens_target: int, seed: int) -> str:
    return _filler(int(n_tokens_target / RATIO[0]), seed)


def _filler(n_tokens_target: int, seed: int) -> str:
    """意味のない文章（毎回同じ seed なら同じ文章）。日本語と英単語の混在で約1.1トークン/語の想定。"""
    r = random.Random(seed)
    n_words = int(n_tokens_target / 1.15)
    out, line = [], []
    for i in range(n_words):
        line.append(r.choice(WORDS))
        if len(line) >= 14:
            out.append(f"{len(out)+1:05d} " + " ".join(line) + "。")
            line = []
    if line:
        out.append(" ".join(line))
    return "\n".join(out)

COPY_TEXT = ("会議の議事録です。出席者は8名、議題は三つでした。第一に、来月の研究会の会場と時間を確定しました。"
             "第二に、紹介状の様式を見直し、記入欄を二つ減らすことにしました。第三に、外来予約の待ち時間について、"
             "午前の枠を一つ増やす案を次回までに検討することになりました。次回は11月20日の17時からです。") * 4

DECODE_TASKS = {
    "copy":  f"次の文章を、一字一句そのまま書き写してください。前置きや説明は不要です。\n\n{COPY_TEXT}",
    "code":  "Pythonで、CSVファイル（列: date,name,score）を読み込み、name ごとの平均・最大・最小を計算して"
             "表形式で表示するスクリプトを書いてください。型ヒントとdocstringをつけ、例外処理も入れてください。説明は不要です。",
    "prose": "秋の夕方、海沿いの町を歩く人の短い物語を書いてください。800字程度で、会話を含めてください。",
}

# ---------------------------------------------------------------- 通信（ストリーミング）
def stream(cl: Client, messages, max_tokens, tag):
    body = {**cl.params(), "messages": messages, "max_tokens": max_tokens, "stream": True,
            "stream_options": {"include_usage": True}, "cache_prompt": True}
    req = urllib.request.Request(cl.ep + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer none"})
    t0 = time.perf_counter(); t_first = None; n = 0; usage = {}; timings = {}
    try:
        resp = urllib.request.urlopen(req, timeout=cl.cfg["timeout"])
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")
    except urllib.error.URLError as e:
        raise ConnectionLost(f"接続できません: {e}")
    with resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except json.JSONDecodeError:
                continue
            usage = obj.get("usage") or usage
            timings = obj.get("timings") or timings
            for ch in obj.get("choices") or []:
                d = ch.get("delta") or {}
                if (d.get("content") or d.get("reasoning_content") or d.get("reasoning")):
                    if t_first is None:
                        t_first = time.perf_counter()
                    n += 1
    t_end = time.perf_counter(); t_first = t_first or t_end
    ptd = usage.get("prompt_tokens_details") or {}
    cached = ptd.get("cached_tokens", timings.get("cache_n"))
    prompt = usage.get("prompt_tokens") or ((timings.get("prompt_n") or 0) + (timings.get("cache_n") or 0)) or None
    comp = usage.get("completion_tokens") or timings.get("predicted_n") or n
    out = {"ttft": round(t_first - t0, 3), "total": round(t_end - t0, 3), "prompt_tokens": prompt, "cached_tokens": cached,
           "completion_tokens": comp,
           "decode_tps": round((comp - 1) / max(t_end - t_first, 1e-6), 1) if comp and comp > 1 else None,
           "server_prefill_tps": timings.get("prompt_per_second"), "server_decode_tps": timings.get("predicted_per_second")}
    with cl.logpath.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.strftime("%H:%M:%S"), "item": tag, "request": {k: v for k, v in body.items() if k != "messages"},
                            "prompt_chars": sum(len(m["content"]) for m in messages), "result": out}, ensure_ascii=False) + "\n")
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def run(a):
    cfg = load_config(a.config)
    cl = Client(cfg, "speedcheck", label=a.label or cfg["label"])
    meta = cl.preflight(versions={"harness": file_sha(HERE / "speedcheck.py", HERE.parent / "benchlib")})
    n_ctx = meta.get("n_ctx") or cfg["n_ctx_min"]
    R = 1 if a.quick else 3
    nonce = lambda: f"[実行ID {random.randrange(10**12)}]\n"
    res = {"label": cl.label, "date": time.strftime("%Y-%m-%d %H:%M"), "n_ctx": n_ctx, "params": cl.params(),
           "prefill": {}, "decode": {}, "cache": {}}
    out = HERE / "results" / f"{cl.label}.json"; out.parent.mkdir(exist_ok=True)
    save = lambda: out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    log = lambda s: print(f"[{time.strftime('%H:%M:%S')}] {s}", file=sys.stderr, flush=True)

    log("トークン数の補正（このモデルの数え方に合わせる）")
    r = stream(cl, [{"role": "user", "content": _filler(4000, seed=7)}], 1, "calibrate")
    RATIO[0] = max(0.3, (r["prompt_tokens"] or 4000) / 4000)
    res["token_ratio"] = RATIO[0]
    log(f"  目標4000 → 実測 {r['prompt_tokens']}（比 {RATIO[0]:.2f}）")
    log("暖機（MoEのエキスパートを読み込ませる）")
    for i in range(2):
        stream(cl, [{"role": "user", "content": nonce() + filler(3000, seed=900 + i) + "\n要約を1文で。"}], 128, "warmup")

    sizes = [s for s in ([4000, 13000, 25000] if a.quick else [4000, 13000, 25000, 48000, 95000]) if s + 4096 < n_ctx]
    for n in sizes:
        rs = []
        for k in range(R):
            try:
                r = stream(cl, [{"role": "user", "content": nonce() + filler(n, seed=n) + "\n\n上の文書の行数は？数字だけ。"}], 1, f"prefill{n}")
            except RuntimeError as e:          # 文脈超過など。記録して次へ
                log(f"  prefill {n//1000}k: {str(e)[:160]}"); rs.append({"error": str(e)[:300], "prefill_tps": None, "ttft": None, "prompt_tokens": None}); break
            r["prefill_tps"] = round(r["prompt_tokens"] / r["ttft"], 1) if r["prompt_tokens"] else None
            rs.append(r)
        res["prefill"][f"{n//1000}k"] = {"runs": rs, "prefill_tps_median": med([r["prefill_tps"] for r in rs]),
                                        "ttft_median": med([r["ttft"] for r in rs]), "prompt_tokens": rs[0]["prompt_tokens"]}
        log(f"prefill {n//1000}k: {res['prefill'][f'{n//1000}k']['prefill_tps_median']} tok/s"); save()

    for name, prompt in DECODE_TASKS.items():
        rs = [stream(cl, [{"role": "user", "content": nonce() + prompt}], 512, f"decode-{name}") for _ in range(R)]
        res["decode"][name] = {"runs": rs, "decode_tps_median": med([r["decode_tps"] for r in rs])}
        log(f"decode {name}: {res['decode'][name]['decode_tps_median']} tok/s"); save()
    for ctxk in (20000, 40000):
        if ctxk + 4096 >= n_ctx:
            continue
        rs = [stream(cl, [{"role": "system", "content": filler(ctxk, seed=ctxk)},
                          {"role": "user", "content": nonce() + DECODE_TASKS["prose"]}], 512, f"decode-ctx{ctxk}") for _ in range(R)]
        res["decode"][f"prose_after_{ctxk//1000}k"] = {"runs": rs, "decode_tps_median": med([r["decode_tps"] for r in rs])}
        log(f"decode（前置き{ctxk//1000}k）: {res['decode'][f'prose_after_{ctxk//1000}k']['decode_tps_median']} tok/s"); save()

    P = 20000
    sysA = {"role": "system", "content": "あなたは業務アシスタントです。\n" + filler(P, seed=111)}
    sysB = {"role": "system", "content": "あなたは別の業務アシスタントです。\n" + filler(P, seed=222)}
    C = res["cache"]
    q = [sysA, {"role": "user", "content": "5行目の最初の語は？"}]
    C["a_same_twice"] = [stream(cl, q, 4, "cache-a1"), stream(cl, q, 4, "cache-a2")]
    C["b_shared_prefix"] = [stream(cl, [sysA, {"role": "user", "content": x}], 4, f"cache-b{i}")
                            for i, x in enumerate(["10行目の最初の語は？", "最後の行の語数は？", "「会議」は何回出ますか？"])]
    hist = [sysA]; C["c_agent_turns"] = []
    for t in range(6):
        hist.append({"role": "user", "content": f"手順{t+1}: 次の結果を確認して、次にやることを1行で。\n{filler(800, seed=1000+t)}"})
        C["c_agent_turns"].append(stream(cl, hist, 16, f"cache-c{t}"))
        hist.append({"role": "assistant", "content": f"手順{t+1}の結果を確認しました。次は手順{t+2}に進みます。"})
    C["d_A_B_A"] = [stream(cl, [sysA, {"role": "user", "content": "3行目は？"}], 4, "cache-dA1"),
                    stream(cl, [sysB, {"role": "user", "content": "3行目は？"}], 4, "cache-dB"),
                    stream(cl, [sysA, {"role": "user", "content": "4行目は？"}], 4, "cache-dA2")]
    res["summary"] = summarize(res); save()
    print(json.dumps(res["summary"], ensure_ascii=False, indent=1))
    log(f"保存: {out}")


def hit(r):
    if r.get("cached_tokens") is not None and r.get("prompt_tokens"):
        return round(r["cached_tokens"] / r["prompt_tokens"], 3)
    return None


def summarize(res):
    s = {f"prefill_{k}_tps": v["prefill_tps_median"] for k, v in res["prefill"].items()}
    s |= {f"decode_{k}_tps": v["decode_tps_median"] for k, v in res["decode"].items()}
    C = res["cache"]
    a = C["a_same_twice"]; s["cache_a"] = f"TTFT {a[0]['ttft']}→{a[1]['ttft']}s, hit {hit(a[1])}"
    s["cache_b_hit"] = [hit(r) for r in C["b_shared_prefix"]]; s["cache_b_ttft"] = [r["ttft"] for r in C["b_shared_prefix"]]
    turns = C["c_agent_turns"][1:]
    tot = sum(r.get("prompt_tokens") or 0 for r in turns); cac = sum(r.get("cached_tokens") or 0 for r in turns)
    s["cache_c_hit_overall"] = round(cac / tot, 3) if tot and any(r.get("cached_tokens") is not None for r in turns) else None
    s["cache_c_ttft"] = [r["ttft"] for r in C["c_agent_turns"]]
    d = C["d_A_B_A"]; s["cache_d"] = f"A {d[0]['ttft']} → B {d[1]['ttft']} → A再 {d[2]['ttft']}s, A再hit {hit(d[2])}"
    s["cache_reported_by_server"] = any(r.get("cached_tokens") is not None for r in C["b_shared_prefix"])
    return s


def compare(a):
    rs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in a.files]
    keys = []
    for r in rs:
        keys += [k for k in r["summary"] if k not in keys]
    print("| 指標 | " + " | ".join(r["label"] for r in rs) + " |\n|---|" + "---|" * len(rs))
    for k in keys:
        print(f"| {k} | " + " | ".join(str(r["summary"].get(k, "")) for r in rs) + " |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--label"); r.add_argument("--quick", action="store_true"); r.add_argument("--config")
    c = sp.add_parser("compare"); c.add_argument("files", nargs="+")
    a = ap.parse_args()
    run(a) if a.cmd == "run" else compare(a)


if __name__ == "__main__":
    main()
