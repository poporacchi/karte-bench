#!/bin/bash
# karte-bench の実行はすべてこのスクリプトから。設定は config.json だけ。
#   bash run_all.sh selftest   採点の自己テスト（モデルを呼ばない、数秒）
#   bash run_all.sh pilot      試し回し（各ベンチ数問ずつ、1回だけ。約1時間）→ 終わったら pilot の zip を送る
#   bash run_all.sh runaway    暴走の原因の切り分け（8問×10回。長いと一晩）
#   bash run_all.sh full       本番（全ベンチ、決めた回数。合計20時間前後）
#   bash run_all.sh pack       結果とログを zip にまとめる（送る用）
# どのモードも Ctrl+C で止めて、同じコマンドで続きから再開できる（終わった問題は飛ばす）。
set -u
export PATH="$HOME/.local/bin:$PATH"
cd "$(dirname "$0")"
MODE="${1:-}"
CFG=config.json
EP=$(python3 -c "import json;print(json.load(open('$CFG'))['endpoint'])")
LABEL=$(python3 -c "import json;print(json.load(open('$CFG'))['label'])")
log() { echo "===== $(date '+%m/%d %H:%M') $* ====="; }
trap 'echo; echo "中断しました。同じコマンドで続きから再開できます"; kill ${PROXY_PID:-0} 2>/dev/null; exit 130' INT

# pytest 用の仮想環境（codecheck がモデルの書いたコードをテストする）
if [ ! -x .venv/bin/python ]; then
  log "仮想環境を作成（pytest）"; python3 -m venv .venv && .venv/bin/pip install -q pytest || { echo "pytest の準備に失敗"; exit 1; }
fi
PY="$PWD/.venv/bin/python"

selftest() {
  local ok=1
  for b in hallucheck pointcheck l1ja codecheck; do
    out=$(cd $b && $PY $b.py selftest); echo "$b: $out"
    [[ "$out" == *"すべて合格"* ]] || ok=0
  done
  [ $ok = 1 ] || { echo "採点の自己テストに失敗。止めます"; exit 1; }
}

JF=""; [ "${NO_JUDGE:-0}" = 1 ] && JF="--no-judge"   # 採点係なしで回すとき（場所の判定は機械照合だけになる）
need_key() {
  [ -n "$JF" ] && return 0
  if [[ "${ANTHROPIC_API_KEY:-}" != sk-ant-* ]]; then
    echo "採点係（Haiku）に ANTHROPIC_API_KEY が必要です: export ANTHROPIC_API_KEY=sk-ant-... をしてから実行"; exit 1
  fi
}

step() {   # step 名前 コマンド…   終わったら印を付け、次回は飛ばす
  local name=$1; shift
  if [ -f "runs/done-$MODE-$name" ]; then log "$name は終了済み"; return 0; fi
  log "$name 開始"
  if "$@"; then touch "runs/done-$MODE-$name"; log "$name 終了"; else echo "$name が失敗（上のメッセージを確認）。同じコマンドで再開できます"; exit 1; fi
}

tooleval() {   # tool-eval-bench は記録用の中継を通して、実際に送った値を残す
  local label=$1; shift
  local nothink=$1; shift
  local maxtok=$1; shift     # 0 = config どおり。文脈を埋める試験では残りの文脈に収まる値にする
  local kw
  kw=$(python3 - "$nothink" "$maxtok" <<'PYEOF'
import json, sys
c = json.load(open("config.json"))
s = c["sampling_nothink"] if sys.argv[1] == "1" else c["sampling"]
mt = int(sys.argv[2]) or (c["thinking_budget"] + c["answer_reserve"])
kw = {"max_tokens": mt, **s}
if sys.argv[1] != "1" and c.get("reasoning_effort"):
    kw["reasoning_effort"] = c["reasoning_effort"]
print(json.dumps(kw))
PYEOF
)
  local up=${EP%/v1}
  python3 tools/capture_proxy.py --upstream "$up" --port 8099 > runs/proxy-$label.log 2>&1 &
  PROXY_PID=$!; sleep 2
  local extra=(); [ "$nothink" = 1 ] && extra=(--no-think)
  tool-eval-bench run --seed 42 ${extra[@]+"${extra[@]}"} "$@" --base-url http://127.0.0.1:8099/v1 --model "$(python3 -c "import json;print(json.load(open('$CFG'))['model'])")" \
    --api-key none --backend unknown --timeout 2400 --backend-kwargs "$kw" \
    --label "$LABEL-$label" --json-file "runs/$LABEL-$label.json"
  local rc=$?
  kill $PROXY_PID 2>/dev/null; mv tools/capture/requests.jsonl "runs/requests-$label.jsonl" 2>/dev/null
  # サーバーエラー・接続切れがあれば「終了済み」にしない（記録は残る。同じコマンドでやり直し）
  local bad
  bad=$(python3 -c "
import json,sys
n=0
for l in open('runs/requests-$label.jsonl'):
    r=json.loads(l); n+= (r.get('status') or 0) >= 500
print(n)" 2>/dev/null || echo 0)
  if [ "$bad" != 0 ]; then
    echo "tool-eval-bench の途中でサーバーエラー・接続切れが $bad 回。結果は不完全なのでやり直します"
    mv "runs/requests-$label.jsonl" "runs/requests-$label-failed-$(date +%H%M).jsonl"; return 1
  fi
  return $rc
}

mkdir -p runs
case "$MODE" in
  selftest) selftest ;;
  pilot)
    selftest; need_key
    step hallucheckA  bash -c "cd hallucheck && $PY hallucheck.py run $JF --cond A --pilot"
    step hallucheckC  bash -c "cd hallucheck && $PY hallucheck.py run $JF --cond C --pilot"
    step pointcheck   bash -c "cd pointcheck && $PY pointcheck.py run $JF --pilot"
    step l1ja         bash -c "cd l1ja && $PY l1ja.py run --pilot"
    step codecheck    bash -c "cd codecheck && PATH=$PWD/.venv/bin:\$PATH $PY codecheck.py run --pilot"
    step toolhelp     bash -c "tool-eval-bench run --help > runs/tool-eval-bench-help.txt 2>&1; true"
    # tool-eval-bench に生成の設定が実際に届くかを確認（思考なし69問、約15〜20分）。requests-pilot-nothink.jsonl を見る
    step tool-nothink tooleval pilot-nothink 1 0
    bash "$0" pack ;;
  runaway)
    selftest
    step runaway      bash -c "cd runaway && PATH=$PWD/.venv/bin:\$PATH $PY runaway.py run --conds ${CONDS:-S,L}"
    bash "$0" pack ;;
  full)
    selftest; need_key
    step pointcheck   bash -c "cd pointcheck && $PY pointcheck.py run $JF"
    step l1ja         bash -c "cd l1ja && $PY l1ja.py run"
    step hallucheckA  bash -c "cd hallucheck && $PY hallucheck.py run $JF --cond A --pubmed"
    step hallucheckC  bash -c "cd hallucheck && $PY hallucheck.py run $JF --cond C --only tr --pubmed"
    step codecheck    bash -c "cd codecheck && PATH=$PWD/.venv/bin:\$PATH $PY codecheck.py run"
    step tool-nothink tooleval nothink 1 0
    # 文脈の75%を埋めると残りは約16k。思考の上限32kは入らないので max_tokens 14000（本番の長い会話でも同じ制約）
    step tool-cp075   tooleval cp075 0 14000 --context-pressure 0.75 --context-size 65536
    step speedcheck   bash -c "cd speedcheck && $PY speedcheck.py run"
    bash "$0" pack ;;
  pack)
    out="$HOME/karte-bench-$LABEL-$(date +%m%d-%H%M).zip"
    zip -qr "$out" config.json runs logs */results -x '*/__pycache__/*' 2>/dev/null
    log "送るファイル: $out" ;;
  *) sed -n 2,9p "$0"; exit 1 ;;
esac
