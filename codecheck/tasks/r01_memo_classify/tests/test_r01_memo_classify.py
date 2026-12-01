import sys; sys.path.insert(0, ".")
import ast
import inspect
import memo_classify as mod
from memo_classify import classify, classify_all


def test_classify_basic():
    assert classify("数日前からの頭痛") == "頭痛"
    assert classify("起立時のふらつき") == "めまい"
    assert classify("MMSE 22点 もの忘れ") == "認知症"
    assert classify("右手の振戦、すくみ足") == "パーキンソン"
    assert classify("両足の痺れ") == "しびれ"
    assert classify("特記事項なし") == "その他"
    assert classify("") == "その他"


def test_priority_order():
    assert classify("頭痛とめまい") == "頭痛"
    assert classify("めまいと物忘れ") == "めまい"
    assert classify("認知機能低下と振戦") == "認知症"
    assert classify("振戦としびれ") == "パーキンソン"


def test_classify_all():
    assert classify_all(["頭痛", "頭痛と吐き気", "しびれ", "異常なし"]) == {"頭痛": 2, "しびれ": 1, "その他": 1}
    assert classify_all([]) == {}


def test_struct_category_keywords_constant():
    kw = getattr(mod, "CATEGORY_KEYWORDS", None)
    assert isinstance(kw, dict)
    assert list(kw.keys()) == ["頭痛", "めまい", "認知症", "パーキンソン", "しびれ"]
    assert all(isinstance(v, tuple) and all(isinstance(k, str) for k in v) for v in kw.values())
    assert "片頭痛" in kw["頭痛"] and "MMSE" in kw["認知症"]


def test_struct_classify_iterates_not_if_chain():
    tree = ast.parse(inspect.getsource(classify))
    fn = tree.body[0]
    ifs = [n for n in ast.walk(fn) if isinstance(n, ast.If)]
    assert len(ifs) <= 1
    loops = [n for n in ast.walk(fn) if isinstance(n, (ast.For, ast.comprehension))]
    assert loops, "CATEGORY_KEYWORDS を走査してください"
    assert "CATEGORY_KEYWORDS" in inspect.getsource(classify)


def test_struct_keywords_drive_behavior(monkeypatch):
    monkeypatch.setitem(mod.CATEGORY_KEYWORDS, "てんかん", ("けいれん",))
    assert classify("けいれん発作") == "てんかん"
