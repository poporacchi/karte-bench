# Additional benchmark: long-form writing (prose)

Part of [karte-bench](https://github.com/poporacchi/karte-bench).
Four local LLMs each wrote one long-form piece in four genres
(logical essay / fiction / scientific-paper style / personal essay),
targeting roughly 1,500-2,000 Japanese characters per piece.
All sixteen outputs are published here in full, including the failures,
so the scores can be checked against the texts.

> 日本語のまとめは末尾にあります。

## Models

| Label in this folder | Model | Notes |
|---|---|---|
| `qwen47` | Qwen3.8-Flash-Next, ddalcu iQ-MLX 4.7bpw, mlx-serve | the author's daily driver |
| `inkling` | Inkling 2 Mini, MLX 8bit, mlx-serve | 17 GB weights |
| `sushi` | Hy4 Flash, STQ 4bpw, sushi (mlx-serve fork) | reasoning_effort: medium |
| `looped` | Looped-Qwen3.8-27B, 8bit, T=3 + LoopCD | loop adapter over Qwen3.8-27B |

Measured on a Mac Studio (M5 Ultra, 256 GB), 2026-12-01 to 2026-12-02.

## Conditions

- Sampling identical to the main benchmark: temperature 0.6 / top_p 0.95 / top_k 20.
- **Generation cap: 6,000 tokens per piece, thinking included.** The cap is
  part of the result: two of the models repeatedly spent the whole cap on
  thinking and delivered an empty or truncated text. Read a 0 as
  "did not deliver under this cap", not as a judgement of writing quality.
- Scoring: the rubric (`rubric.md`) was fixed before generation. Muse (Meta's AI,
  an AI judge) scored the texts blind, without model names; `key.json` is the
  blind key, opened only after scoring. Single judge, no inter-rater
  agreement measured. Per-axis scores and the judge's notes are in
  `scores-by-muse.json`.
- One task per genre. Treat the numbers as tendencies, not rankings.

## Scores (25 per genre)

| Genre | Qwen FlashNext | Inkling 2 Mini | Hy4 Flash (sushi) | Looped Qwen T=3 |
|---|---|---|---|---|
| g1 logic | 24 | 20 | **25** | 20 |
| g2 novel | 22 | 19 | 5 | 0 |
| g3 paper | 19 | 20 | 0 | 0 |
| g4 essay | 23 | 21 | 20 | 0 |
| **Total** | **88** | **80** | **50** | **20** |

## How to read this

Quality ceiling and delivery rate are different axes. Hy4 took the only
perfect score (logic, 25) and also produced a novel that stops after
33 characters and an empty paper-style piece. Looped Qwen wrote a solid
logic piece (20) and returned nothing at all for the other three genres.
Qwen FlashNext and Inkling delivered all four genres at a stable level.
Which model "writes best" depends on whether the cap in your own workflow
looks like this one.

## Files

- `prompts.json` — the four tasks as given to the models (all fictional;
  the paper-style task is built on an invented results table).
- `rubric.md` — the scoring rubric, fixed in advance.
- `outputs/g<genre>__<model>.md` — the sixteen raw outputs, unedited.
  Files for empty responses contain only an HTML comment saying so.
- `scores-by-muse.json` — per-axis scores and judge notes (by blind letter).
- `key.json` — which blind letter was which model, per genre.

---

## 日本語のまとめ

karte-bench の追加ベンチ（文章生成）の課題文・ルーブリック・生成本文16本・
採点結果を、失敗した出力も含めてそのまま公開するものです。

- 4ジャンル（論理・小説・論文調・エッセイ）× 4モデル、各1本、目標は約1,500〜2,000字
- 生成上限は思考込みで6,000トークン。この条件で Hy4 と Looped は思考で上限を
  使い切り、空回答や途絶を繰り返しました。0点は「質」ではなく「この条件で
  納品できなかった」ことを表します
- 採点は、生成前に固定したルーブリックで、モデル名を伏せて Meta の AI「Muse」が
  行いました。判定者は1名（1モデル）で、一致率は取っていません
- 合計は Qwen 88、Inkling 80、Hy4 50、Looped 20。ただし Hy4 は論理で唯一の
  満点（25点）を取っており、「書けたときの質」と「納品率」は別軸です
