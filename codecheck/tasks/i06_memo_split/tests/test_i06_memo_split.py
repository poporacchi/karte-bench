import sys; sys.path.insert(0, ".")
from memo_split import split_memo


def test_example():
    t = "山田さん 血圧 高め 改行 次回 採血 次の患者 佐藤さん めまい 改行 MRI 予約 以上。"
    assert split_memo(t) == ["山田さん 血圧 高め\n次回 採血", "佐藤さん めまい\nMRI 予約"]


def test_fullwidth_space_and_punct():
    t = "山田さん　頭痛、改行、CT　予約。次の患者、佐藤さん　しびれ 以上"
    assert split_memo(t) == ["山田さん 頭痛\nCT 予約。", "佐藤さん しびれ"]


def test_bekken_and_leading_marker():
    t = "次の患者 田中さん 振戦 別件 来週 カンファ 改行 資料 準備"
    assert split_memo(t) == ["田中さん 振戦", "来週 カンファ\n資料 準備"]


def test_no_markers():
    assert split_memo("鈴木さん 経過良好") == ["鈴木さん 経過良好"]


def test_empty_cases():
    assert split_memo("") == []
    assert split_memo("以上。") == []
    assert split_memo("次の患者 次の患者") == []


def test_ijou_in_middle_kept():
    out = split_memo("MMSE 24点以上 で正常 改行 再検 以上")
    assert out == ["MMSE 24点以上 で正常\n再検"]


def test_collapse_spaces_and_empty_lines():
    out = split_memo("a   b 改行 改行 c")
    assert out == ["a b\nc"]
