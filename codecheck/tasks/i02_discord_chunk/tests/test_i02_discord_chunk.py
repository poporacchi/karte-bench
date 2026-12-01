import sys; sys.path.insert(0, ".")
from discord_chunk import chunk_message


def _strip_fences(s):
    return "\n".join(l for l in s.split("\n") if not l.strip().startswith("```"))


def test_empty():
    assert chunk_message("") == []


def test_short():
    assert chunk_message("こんにちは", 10) == ["こんにちは"]


def test_exact_limit():
    t = "a" * 2000
    assert chunk_message(t) == [t]


def test_plain_hard_cut():
    t = "a" * 2001
    assert chunk_message(t) == ["a" * 2000, "a"]


def test_prefer_newline():
    assert chunk_message("a" * 10 + "\n" + "b" * 10, 15) == ["a" * 10 + "\n", "b" * 10]


def test_emoji_counted_as_one():
    out = chunk_message("😀" * 2001)
    assert [len(c) for c in out] == [2000, 1]


def test_within_limit_and_content_preserved():
    text = "\n".join(f"行{i} " + "あ" * 40 for i in range(80))
    out = chunk_message(text, 500)
    assert len(out) > 1
    assert all(len(c) <= 500 for c in out)
    assert "".join(out) == text


def test_code_fence_closed_and_reopened():
    code = "\n".join(f"print({i})" for i in range(60))
    text = "説明\n```python\n" + code + "\n```\n終わり"
    out = chunk_message(text, 200)
    assert len(out) > 1
    for c in out:
        assert len(c) <= 200
        fences = [l for l in c.split("\n") if l.strip().startswith("```")]
        assert len(fences) % 2 == 0, c
    assert out[1].startswith("```python\n")
    assert _strip_fences("".join(out)) == _strip_fences(text)


def test_code_fence_without_lang():
    text = "```\n" + "\n".join("x" * 20 for _ in range(30)) + "\n```"
    out = chunk_message(text, 100)
    assert len(out) > 1
    assert out[1].startswith("```\n")
    assert all(len(c) <= 100 for c in out)
