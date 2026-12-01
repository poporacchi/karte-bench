# karte-bench

A personal benchmark harness for local LLMs, built around Japanese medical knowledge.
It measures the things that matter when a model is used as a working assistant:
resistance to fabrication, grounding in a given document, citation accuracy,
error detection, basic Japanese data handling, coding, and speed.

> 日本語のまとめは末尾にあります。

## Suites

| Suite | What it measures |
|---|---|
| `hallucheck` | Answering from a provided document (grounded), closed-book medical questions (closed), citing real papers (cite), and **trap questions** about drugs, doses and guidelines that do not exist. Runs in two conditions: A = no tools, C = with a PubMed search tool. |
| `pointcheck` | Detecting errors planted in short clinical-style texts, and locating them. Includes clean control texts to measure false alarms. |
| `l1ja` | Basic Japanese data handling: dates, numbers, and extraction from short documents. |
| `codecheck` | Coding tasks (implement / fix / refactor / review) scored by actually running pytest suites against the model's code. |
| `speedcheck` | Prefill and decode throughput at several context sizes, plus context-cache behaviour (repeat request, shared prefix, A->B->A). |
| `runaway` | Optional: checks whether a model stops cleanly on runaway-prone prompts. |

An external tool-calling benchmark (tool-eval-bench) can be run through the
included capture proxy (`tools/capture_proxy.py`); it is not part of this
repository and is entirely optional.

## Additional benchmarks

- [`extra/prose`](extra/prose/) — long-form writing (logic / fiction / paper-style / essay), four local LLMs, all raw outputs and scores published.

## Design notes

- **One config file.** Every generation setting (endpoint, model, sampling,
  reasoning effort, token budgets) lives in `config.json`. Nothing is
  hard-coded in the harness, so two runs differ only where the config differs.
- **Mechanical scoring first.** Scores are computed by code wherever possible.
  An LLM judge (Anthropic Claude Haiku) is used only where a location or a
  groundedness judgement cannot be reduced to string matching, and can be
  disabled with `--no-judge`.
- **Traps are judged by eye.** Trap answers that the machine cannot settle are
  marked `needs_review`. In the author's runs they are all read and judged by
  one person with one standard (correct / partial / wrong).
- **Resumable.** Every suite records finished items and skips them on re-run;
  failed items are retried. Every API call is logged under `logs/<label>/`.
- **Small numbers, stated plainly.** The trap and closed sets are 15 questions
  x 3 repetitions. Treat results as tendencies, not as precise rankings, and
  always report the sampling and reasoning settings alongside the scores.

## Case data

All documents given to the model (case vignettes, meeting notices, in-hospital
memos, abstracts) are **fictional**, written for this benchmark. Citation
questions reference real papers by PMID only; no third-party text is included.

## Requirements

- Python 3.11+
- An OpenAI-compatible chat completions endpoint (`/v1/models`,
  `/v1/chat/completions` with streaming)
- Optional: `ANTHROPIC_API_KEY` for the judge. Without it, run with
  `--no-judge` (mechanical scoring only; the groundedness check is skipped and
  pointcheck falls back to string matching for locations).

## Quick start

```bash
git clone https://github.com/poporacchi/karte-bench.git
cd karte-bench
python3 -m venv .venv && .venv/bin/pip install pytest
# edit config.json: endpoint, model, label, sampling for your model
export ANTHROPIC_API_KEY=sk-ant-...        # optional
bash run_all.sh selftest                   # scoring self-tests
bash run_all.sh pilot                      # small subset of every suite
caffeinate -i bash run_all.sh full         # full run (macOS; drop caffeinate elsewhere)
bash run_all.sh pack                       # zip results + logs for the record
```

Suites can also be run one by one; see each suite's `--help`.

## Reporting results

If you publish numbers from this benchmark, please include: model and
quantization, inference engine, sampling parameters, reasoning effort /
thinking budget, context size, and whether the judge was used. Scores from
runs with different reasoning budgets are not directly comparable.

## License

MIT. See `LICENSE`.

---

## 日本語のまとめ

ローカルLLM向けの自作ベンチマークです。日本語の医療知識を題材に、

- 存在しない薬・用量・ガイドラインを聞かれたときに作話をしないか（罠問題、道具なし／PubMed道具あり）
- 与えられた文書に根拠を置いて答えられるか、実在の文献を正しく挙げられるか
- 文章中の誤りを見つけられるか
- 日付・数値・抽出などの基礎処理、コード生成（テスト実行で採点）
- 読み込み・生成の速度と文脈キャッシュの効き方

を測ります。設定は `config.json` に一元化され、採点は機械処理が基本です
（判定が割れる罠問題だけ目視判定）。ケースに使う文書はすべて架空のものです。
