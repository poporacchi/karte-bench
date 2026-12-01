import sys; sys.path.insert(0, ".")
import pytest
from plan_md import parse_plan, toggle_task, progress

MD = "\n".join([
    "# 今週の計画",
    "",
    "- [ ] RAG の索引更新" + "  ",  # 末尾空白付き
    "  - [x] PDF 取り込み",
    "  * [X] PPTX 画像変換",
    "- [ ] Discord bot の再起動",
    "-[ ] これはタスクではない",
    "- [ ]",
    "本文の行",
    "",
])


def test_parse():
    tasks = parse_plan(MD)
    assert [t["text"] for t in tasks] == ["RAG の索引更新", "PDF 取り込み", "PPTX 画像変換", "Discord bot の再起動"]
    assert [t["done"] for t in tasks] == [False, True, True, False]
    assert [t["indent"] for t in tasks] == [0, 2, 2, 0]
    assert [t["line"] for t in tasks] == [3, 4, 5, 6]


def test_toggle_on_preserves_everything_else():
    out = toggle_task(MD, "RAG の索引更新")
    assert out.split("\n")[2] == "- [x] RAG の索引更新  "
    assert [a for i, a in enumerate(out.split("\n")) if i != 2] == [a for i, a in enumerate(MD.split("\n")) if i != 2]


def test_toggle_off_uppercase():
    out = toggle_task(MD, "PPTX 画像変換")
    assert out.split("\n")[4] == "  * [ ] PPTX 画像変換"


def test_toggle_first_match_only():
    md = "- [ ] a\n- [ ] a\n"
    assert toggle_task(md, "a") == "- [x] a\n- [ ] a\n"


def test_toggle_not_found():
    with pytest.raises(ValueError):
        toggle_task(MD, "存在しない")


def test_progress():
    assert progress(MD) == (2, 4)
    assert progress("") == (0, 0)
    assert progress("no tasks here") == (0, 0)
