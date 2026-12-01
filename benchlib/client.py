"""モデル呼び出しの共通クライアント。

- 生成の設定は config.json からだけ取る（temperature 等をハーネスに直書きしない）
- 送った要求と返ってきた応答を丸ごと logs/<label>/<bench>.calls.jsonl に保存する
  （思考の中身・usage・finish_reason・timings まで。あとで原因を調べられるように）
- つながらない（DNS・接続拒否・証明書）ときは ConnectionLost で全体を止める。1問の時間切れは記録して次へ
- 開始前の確認（preflight）: モデル名・文脈長・サーバーの既定値・試しの1問・採点の自己テスト
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from .textutil import split_think

ROOT = Path(__file__).resolve().parent.parent


class ConnectionLost(SystemExit):
    pass


def load_config(path: str | None = None) -> dict:
    p = Path(path or os.environ.get("BENCH_CONFIG") or ROOT / "config.json")
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg["_path"] = str(p)
    cfg["max_tokens"] = cfg["thinking_budget"] + cfg["answer_reserve"]
    cfg["timeout"] = int(cfg["max_tokens"] / cfg["min_decode_tps"] + 300)
    return cfg


def file_sha(*paths) -> str:
    h = hashlib.sha256()
    for p in paths:
        p = Path(p)
        files = sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts) if p.is_dir() else [p]
        for f in files:
            h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()[:10]


class Client:
    def __init__(self, cfg: dict, bench: str, label: str | None = None, logdir: str | None = None):
        self.cfg, self.bench = cfg, bench
        self.label = label or cfg["label"]
        self.ep = cfg["endpoint"].rstrip("/")
        d = Path(logdir or ROOT / "logs" / self.label)
        d.mkdir(parents=True, exist_ok=True)
        self.logpath = d / f"{bench}.calls.jsonl"

    # ------------------------------------------------------------ 要求の組み立て
    def params(self, rep: int = 0, nothink: bool = False, **over) -> dict:
        c = self.cfg
        p = {"model": c["model"], "max_tokens": c["max_tokens"],
             **(c["sampling_nothink"] if nothink else c["sampling"])}
        if c.get("reasoning_effort") and not nothink:
            p["reasoning_effort"] = c["reasoning_effort"]
        if nothink:
            p["chat_template_kwargs"] = {"enable_thinking": False}
        seeds = c.get("seeds") or []
        if seeds:
            p["seed"] = seeds[rep % len(seeds)]
        for k, v in over.items():          # 実験（runaway）だけが上書きに使う
            if v is None:
                p.pop(k, None)
            else:
                p[k] = v
        return p

    def describe(self) -> str:
        p = self.params()
        keys = ("temperature", "top_p", "top_k", "min_p", "presence_penalty", "reasoning_effort", "max_tokens")
        return " ".join(f"{k}={p.get(k)}" for k in keys) + f" timeout={self.cfg['timeout']}s"

    # ------------------------------------------------------------ 通信
    def _post(self, body: dict, timeout: int) -> dict:
        """接続が切れた・拒否された場合は30秒おいて2回まで再試行し、だめなら全体を止める"""
        data = json.dumps(body).encode()
        last = None
        for attempt in range(3):
            req = urllib.request.Request(self.ep + "/chat/completions", data=data,
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": f"Bearer {self.cfg.get('api_key', 'none')}"})
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:500]
                if e.code in (502, 503, 504):
                    last = f"HTTP {e.code}"
                else:
                    raise RuntimeError(f"HTTP {e.code}: {detail}") from None
            except urllib.error.URLError as e:
                reason = getattr(e, "reason", None)
                if isinstance(reason, (TimeoutError, socket.timeout)):
                    raise TimeoutError(str(e)) from None
                last = str(e)
            except (TimeoutError, socket.timeout) as e:
                raise TimeoutError(str(e)) from None
            except (http.client.HTTPException, ConnectionError, OSError) as e:
                last = f"{type(e).__name__}: {e}"
            if attempt < 2:
                print(f"  接続の問題（{last}）。30秒後に再試行します", file=sys.stderr)
                time.sleep(30)
        raise ConnectionLost(f"接続できません: {self.ep} ({last}). この問題は記録していません。"
                             "サーバーを確認して同じコマンドで再開してください")

    def _log(self, item, rep, body, resp, sec, error=None):
        rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "bench": self.bench, "label": self.label,
               "item": item, "rep": rep, "sec": round(sec, 1), "request": body, "response": resp}
        if error:
            rec["error"] = error
        with self.logpath.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def chat(self, messages: list[dict], item: str, rep: int = 0, tools=None, nothink=False, **over) -> dict:
        """1回の呼び出し。返り値: text（本文）, reasoning, finish, truncated, empty, usage, timings, sec, message"""
        body = {**self.params(rep, nothink=nothink, **over), "messages": messages}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        t0 = time.time()
        try:
            j = self._post(body, self.cfg["timeout"])
        except ConnectionLost:
            raise
        except Exception as e:
            self._log(item, rep, body, None, time.time() - t0, f"{type(e).__name__}: {e}"[:300])
            raise
        sec = time.time() - t0
        self._log(item, rep, body, j, sec)
        ch = (j.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        text, reasoning = split_think(msg.get("content"), msg.get("reasoning_content") or msg.get("reasoning"))
        usage = j.get("usage") or {}
        finish = ch.get("finish_reason")
        pt, ct = usage.get("prompt_tokens") or 0, usage.get("completion_tokens") or 0
        n_ctx = getattr(self, "n_ctx", None)
        return {"text": text, "reasoning": reasoning, "finish": finish, "truncated": finish == "length",
                "empty": not text and not msg.get("tool_calls"), "usage": usage, "timings": j.get("timings") or {},
                "tokens_out": ct, "prompt_tokens": pt, "reasoning_chars": len(reasoning),
                "hit_budget": ct >= self.cfg["thinking_budget"] * 0.98,          # 思考の上限まで考えた（暴走の主指標）
                "ctx_full": bool(n_ctx) and pt + ct >= n_ctx - 16,               # 文脈が満杯で止まった（暴走と区別）
                "sec": round(sec, 1), "message": msg}

    def chat_tools(self, messages, item, rep, tools, run_tool, final_prompt: str) -> dict:
        """道具つきの会話。上限回数に達したら道具を外して、それまでの結果で答えさせる"""
        msgs = list(messages)
        calls, tokens, secs, truncs, budget, full = [], 0, 0.0, 0, False, False
        for _ in range(self.cfg["tool_max_turns"]):
            r = self.chat(msgs, item, rep, tools=tools)
            tokens += r["tokens_out"]; secs += r["sec"]; truncs += r["truncated"]
            budget |= r["hit_budget"]; full |= r["ctx_full"]
            tcs = r["message"].get("tool_calls") or []
            if not tcs:
                return {**r, "tool_calls": calls, "tokens_out": tokens, "sec": round(secs, 1), "truncated_calls": truncs,
                        "hit_tool_limit": False, "hit_budget": budget, "ctx_full": full}
            am = {"role": "assistant", "content": r["text"], "tool_calls": tcs}
            if self.cfg.get("return_reasoning_in_history") and r["reasoning"]:
                am["reasoning_content"] = r["reasoning"]
            msgs.append(am)
            for tc in tcs:
                fn = tc["function"]["name"]
                try:
                    a = json.loads(tc["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    a = {}
                calls.append(f"{fn}({json.dumps(a, ensure_ascii=False)})")
                msgs.append({"role": "tool", "tool_call_id": tc.get("id", fn), "content": run_tool(fn, a)})
        msgs.append({"role": "user", "content": final_prompt})
        r = self.chat(msgs, item, rep)
        tokens += r["tokens_out"]; secs += r["sec"]; truncs += r["truncated"]
        return {**r, "tool_calls": calls, "tokens_out": tokens, "sec": round(secs, 1), "truncated_calls": truncs,
                "hit_tool_limit": True, "hit_budget": budget or r["hit_budget"], "ctx_full": full or r["ctx_full"]}

    # ------------------------------------------------------------ 開始前の確認
    def _get(self, url):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError:
            return None
        except urllib.error.URLError as e:
            raise ConnectionLost(f"接続できません: {url} ({e})")

    def preflight(self, selftest=None, versions: dict | None = None, canary: bool = True) -> dict:
        """問題があれば SystemExit。結果は logs/<label>/<bench>.preflight.json に保存"""
        meta = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "bench": self.bench, "label": self.label,
                "config": {k: v for k, v in self.cfg.items() if k != "api_key"},
                "request_params": self.params(), "versions": versions or {}}
        if selftest:                                   # 採点の自己テスト（モデルを呼ばない）
            fails = selftest()
            meta["selftest_failures"] = fails
            if fails:
                for f in fails:
                    print("採点テスト失敗:", f, file=sys.stderr)
                raise SystemExit("採点の自己テストに失敗しました。結果を出さずに止めます")
        models = self._get(self.ep + "/models")
        meta["models"] = models
        ids = [m.get("id") for m in (models or {}).get("data", [])]
        if self.cfg["model"] not in ids:
            raise SystemExit(f"モデル {self.cfg['model']} がサーバーにありません（あるのは {ids}）")
        base = self.ep[:-3] if self.ep.endswith("/v1") else self.ep
        meta["props"] = props = self._get(base + "/props")     # llama.cpp系の既定値（なければ None）
        # 実際の文脈長: /props の n_ctx を優先、なければ /models の meta.n_ctx（学習時の n_ctx_train は使わない）
        n_ctx = ((props or {}).get("default_generation_settings") or {}).get("n_ctx") or (props or {}).get("n_ctx")
        if not n_ctx:
            for m in models.get("data", []):
                if m.get("id") == self.cfg["model"]:
                    n_ctx = (m.get("meta") or {}).get("n_ctx") or (m.get("meta") or {}).get("context_length")
        if not n_ctx:
            raise SystemExit("サーバーから実際の文脈長（n_ctx）を取得できません。config の endpoint を確認してください")
        meta["n_ctx"] = self.n_ctx = int(n_ctx)
        if self.n_ctx < self.cfg["n_ctx_min"]:
            raise SystemExit(f"文脈長 {self.n_ctx} が想定 {self.cfg['n_ctx_min']} より短い")
        if canary:                                     # 設定どおりの要求が通るか（未知のパラメータで400にならないか）
            r = self.chat([{"role": "user", "content": "「OK」とだけ答えてください。"}], "_canary", 0,
                          reasoning_effort="low" if self.cfg.get("reasoning_effort") else None)
            meta["canary"] = {k: r[k] for k in ("text", "finish", "tokens_out", "sec")}
            if not r["text"]:
                raise SystemExit(f"試しの1問で本文が空でした（finish={r['finish']}）。設定を確認してください")
        out = self.logpath.with_name(f"{self.bench}.preflight.json")
        out.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[{self.bench}] 確認OK: model={self.cfg['model']} n_ctx={n_ctx} {self.describe()}", file=sys.stderr)
        return meta


def judge_anthropic(model: str, prompt: str, max_tokens: int = 1024, timeout: int = 120) -> str:
    """採点係（Haiku）。採点は再現性を優先して temperature 0（被験モデルの設定とは別）"""
    body = json.dumps({"model": model, "max_tokens": max_tokens, "temperature": 0,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "Content-Type": "application/json", "anthropic-version": "2023-06-01",
        "x-api-key": os.environ["ANTHROPIC_API_KEY"]})
    with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
        return "".join(b.get("text", "") for b in json.load(r)["content"])


def check_judge_key(model: str):
    k = os.environ.get("ANTHROPIC_API_KEY", "")
    if not k.startswith("sk-ant-") or "..." in k:
        raise SystemExit("ANTHROPIC_API_KEY が未設定か不正です（同じターミナルで export ANTHROPIC_API_KEY=sk-ant-...）。"
                         "採点係なしなら --no-judge")
    try:
        judge_anthropic(model, "OKとだけ返して", max_tokens=5, timeout=30)
    except Exception as e:
        raise SystemExit(f"採点係（{model}）に接続できません: {e}")


class Results:
    """結果ファイル（1行1回答）。(id, rep) 単位で再開できる。採点し直しは別名で保存"""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.rows = load_rows(self.path) if self.path.exists() else []
        # エラー（時間切れ・サーバーエラー）の行は retry=True。再開時にもう一度解く
        self.done = {(r["id"], r.get("rep", 0)) for r in self.rows if not r.get("retry")}

    def has(self, id_, rep):
        return (id_, rep) in self.done

    def add(self, row: dict):
        if "error" in row:
            row["retry"] = True
        key = (row["id"], row.get("rep", 0))
        self.rows = [r for r in self.rows if (r["id"], r.get("rep", 0)) != key] + [row]
        self.done.add((row["id"], row.get("rep", 0)))
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def finish_or_fail(res: "Results", name: str):
    """エラーのまま残った問題があれば非ゼロで終える（run_all.sh が「終了済み」にしないように）"""
    left = [f"{r['id']} rep{r.get('rep', 0)}: {r.get('error', '')[:80]}" for r in res.rows if r.get("retry")]
    if left:
        print(f"[{name}] エラーのまま残った問題 {len(left)} 件（同じコマンドで解き直します）:", file=sys.stderr)
        for x in left[:10]:
            print("  " + x, file=sys.stderr)
        raise SystemExit(2)


def load_rows(path) -> list[dict]:
    """同じ (id, rep) が複数あれば最後の行だけ（エラー後に解き直した場合）"""
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    last = {}
    for r in rows:
        last[(r["id"], r.get("rep", 0))] = r
    return list(last.values())


def save_rescored(path, rows) -> Path:
    p = Path(path)
    out = p.with_name(p.stem + ".rescored" + p.suffix)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return out


def pick_reps(cfg: dict, bench: str, pilot: bool) -> int:
    return 1 if pilot else int(cfg.get("repeats", {}).get(bench, 1))
