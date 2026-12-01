import sys; sys.path.insert(0, ".")
from mask_text import mask_brackets, mask_ids, mask_all


def test_single():
    assert mask_brackets("【山田太郎】が来院") == "【***】が来院"


def test_multiple_in_one_line():
    assert mask_brackets("【山田】と【佐藤】が来院") == "【***】と【***】が来院"
    assert mask_brackets("【a】【b】【c】") == "【***】【***】【***】"


def test_multiline():
    assert mask_brackets("【山田】\n【佐藤】") == "【***】\n【***】"


def test_unclosed_kept():
    assert mask_brackets("【山田 と 佐藤") == "【山田 と 佐藤"
    assert mask_brackets("なし") == "なし"
    assert mask_brackets("") == ""


def test_ids_and_all():
    assert mask_ids("ID: 12345678 の患者") == "ID:*** の患者"
    assert mask_ids("ID：00001234") == "ID:***"
    assert mask_ids("ID:123") == "ID:123"
    assert mask_all("【山田】ID:12345678 と【佐藤】ID:87654321") == "【***】ID:*** と【***】ID:***"
