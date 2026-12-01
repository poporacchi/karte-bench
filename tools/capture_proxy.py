#!/usr/bin/env python3
"""capture_proxy — OpenClaw（や tool-eval-bench）が実際にモデルへ送っている要求を記録する中継

  OpenClaw → この中継（127.0.0.1:8091）→ 本物のサーバー（oMLX や Strata）
要求の中身（temperature・max_tokens・思考の設定・道具の定義・システム文・会話）と応答をそのまま
capture/requests.jsonl に1行ずつ保存する。ストリーミングの応答はそのまま流しつつ記録する。

使い方（サーバーのターミナル。止めるのは Ctrl+C）:
  python3 capture_proxy.py --upstream http://127.0.0.1:8090 --port 8091          # oMLX の前に置く
  python3 capture_proxy.py --upstream https://your-server.example.com --port 8099   # Strata の前に置く
  python3 capture_proxy.py --summary capture/requests.jsonl                     # 記録の要点を表示
記録には会話の中身がそのまま入る。練習用の会話だけで使い、患者情報は入れない。
"""
from __future__ import annotations

import argparse
import http.server
import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "capture"


class Handler(http.server.BaseHTTPRequestHandler):
    upstream = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _forward(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        url = self.upstream.rstrip("/") + self.path
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "accept-encoding", "connection")}
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "method": method, "path": self.path}
        try:
            req_json = json.loads(body) if body else None
        except Exception:
            req_json = {"_raw": body[:2000].decode("utf-8", "replace")}
        rec["request"] = req_json
        t0 = time.time()
        try:
            resp = urllib.request.urlopen(req, timeout=3600, context=ssl.create_default_context())
            status = resp.status
        except urllib.error.HTTPError as e:
            resp, status = e, e.code
        except Exception as e:      # 上流につながらない → 502 を返して記録（黙って切らない）
            msg = json.dumps({"error": f"upstream unreachable: {type(e).__name__}: {e}"}).encode()
            self.send_response(502); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(msg))); self.end_headers(); self.wfile.write(msg)
            rec |= {"status": 502, "error": str(e)[:300], "sec": round(time.time() - t0, 1)}
            OUT.mkdir(exist_ok=True)
            with (OUT / "requests.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[{rec['t']}] 502 上流につながりません: {e}", file=sys.stderr)
            return
        ctype = resp.headers.get("Content-Type", "")
        self.send_response(status)
        for k, v in resp.headers.items():
            if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                self.send_header(k, v)
        stream = "text/event-stream" in ctype
        if stream:
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            chunks = []
            while True:
                data = resp.read1(65536) if hasattr(resp, "read1") else resp.read(65536)
                if not data:
                    break
                chunks.append(data)
                self.wfile.write(f"{len(data):X}\r\n".encode() + data + b"\r\n"); self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            rec["response_stream"] = b"".join(chunks).decode("utf-8", "replace")[-20000:]
        else:
            data = resp.read()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            try:
                rec["response"] = json.loads(data)
            except Exception:
                rec["response_raw"] = data[:2000].decode("utf-8", "replace")
        rec["status"] = status
        rec["sec"] = round(time.time() - t0, 1)
        OUT.mkdir(exist_ok=True)
        with (OUT / "requests.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if self.path.endswith("/chat/completions") and isinstance(req_json, dict):
            keys = {k: req_json.get(k) for k in ("model", "temperature", "top_p", "max_tokens", "max_completion_tokens",
                                                   "reasoning_effort", "stream") if k in req_json}
            print(f"[{rec['t']}] {status} {self.path} {keys} tools={len(req_json.get('tools') or [])} "
                  f"messages={len(req_json.get('messages') or [])} {rec['sec']}s", file=sys.stderr)

    def do_POST(self):
        self._forward("POST")

    def do_GET(self):
        self._forward("GET")


def summary(path):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    chats = [r for r in rows if r["path"].endswith("/chat/completions") and isinstance(r.get("request"), dict)]
    print(f"記録 {len(rows)} 件（chat {len(chats)} 件）")
    seen = {}
    for r in chats:
        q = r["request"]
        for k, v in q.items():
            if k in ("messages", "tools"):
                continue
            seen.setdefault(k, set()).add(json.dumps(v, ensure_ascii=False)[:80])
    print("送っているパラメータ:")
    for k, v in sorted(seen.items()):
        print(f"  {k}: {', '.join(sorted(v))}")
    if chats:
        q = chats[0]["request"]
        sysm = [m for m in q.get("messages", []) if m.get("role") == "system"]
        print(f"システム文: {len(sysm)} 個、合計 {sum(len(str(m.get('content'))) for m in sysm)} 文字")
        print(f"道具の定義: {len(q.get('tools') or [])} 個（{', '.join(t.get('function', {}).get('name', '?') for t in (q.get('tools') or []))[:400]}）")
        roles = [m.get("role") for m in chats[-1]["request"].get("messages", [])]
        print(f"最後の要求の会話: {roles}")
        hist_reason = any("reasoning_content" in m for r in chats for m in r["request"].get("messages", []))
        print(f"履歴に思考（reasoning_content）を戻しているか: {hist_reason}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream"); ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--bind", default="127.0.0.1"); ap.add_argument("--summary")
    a = ap.parse_args()
    if a.summary:
        return summary(a.summary)
    if not a.upstream:
        sys.exit("--upstream を指定してください")
    Handler.upstream = a.upstream
    srv = http.server.ThreadingHTTPServer((a.bind, a.port), Handler)
    print(f"中継中: http://{a.bind}:{a.port} → {a.upstream}  記録: {OUT/'requests.jsonl'}  （止めるのは Ctrl+C）", file=sys.stderr)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
