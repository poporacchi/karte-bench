import sys; sys.path.insert(0, ".")
from rag_chunk import split_sentences, chunk_sentences


def test_split_sentences():
    assert split_sentences("あ。い。\nう\n\n え 。") == ["あ。", "い。", "う", "え 。"]
    assert split_sentences("") == []
    assert split_sentences("。。") == ["。", "。"]


def test_example():
    assert chunk_sentences("あ。い。う。え。", max_chars=4, overlap=1) == ["あ。い。", "い。う。", "う。え。"]


def test_no_overlap():
    assert chunk_sentences("あ。い。う。え。お。", max_chars=4, overlap=0) == ["あ。い。", "う。え。", "お。"]


def test_single_long_sentence_alone():
    text = "短い。" + "長" * 20 + "。" + "次。"
    out = chunk_sentences(text, max_chars=10, overlap=1)
    assert out == ["短い。", "長" * 20 + "。", "次。"]


def test_overlap_trimmed_when_too_long():
    # 引き継ぎ文(5文字)+新文(6文字)=11 > 10 なので引き継ぎを捨てる
    out = chunk_sentences("あいうえ。かきくけこ。さしすせそた。", max_chars=10, overlap=1)
    assert out == ["あいうえ。", "かきくけこ。", "さしすせそた。"]


def test_each_chunk_within_limit_and_all_text_covered():
    text = "".join(f"文{i}。" for i in range(50))
    out = chunk_sentences(text, max_chars=20, overlap=2)
    assert all(len(c) <= 20 for c in out)
    assert out[0].startswith("文0。")
    assert out[-1].endswith("文49。")
    assert "".join(out).count("文10。") >= 1


def test_empty():
    assert chunk_sentences("", 100, 1) == []
    assert chunk_sentences("\n\n", 100, 1) == []
