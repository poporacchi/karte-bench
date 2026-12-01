import sys; sys.path.insert(0, ".")
import ast
import inspect
import drug_norm as mod
from drug_norm import normalize_drug, normalize_rows


def test_normalize_drug():
    assert normalize_drug("レケンビ") == "レカネマブ"
    assert normalize_drug("Lecanemab") == "レカネマブ"
    assert normalize_drug(" LECANEMAB ") == "レカネマブ"
    assert normalize_drug("ﾚｶﾈﾏﾌﾞ") == "レカネマブ"
    assert normalize_drug("ドネペジル塩酸塩") == "ドネペジル"
    assert normalize_drug("アリセプト") == "ドネペジル"
    assert normalize_drug("メマリー") == "メマンチン"
    assert normalize_drug("リバスタッチ") == "リバスチグミン"
    assert normalize_drug("ケサンラ") == "ドナネマブ"


def test_unknown_passthrough_nfkc():
    assert normalize_drug(" ﾚﾎﾞﾄﾞﾊﾟ ") == "レボドパ"
    assert normalize_drug("Levodopa") == "Levodopa"
    assert normalize_drug("") == ""


def test_normalize_rows_new_list():
    rows = [{"patient_id": "P1", "drug": "レケンビ"}, {"patient_id": "P2", "drug": "Donepezil"}]
    out = normalize_rows(rows)
    assert out == [{"patient_id": "P1", "drug": "レカネマブ"}, {"patient_id": "P2", "drug": "ドネペジル"}]
    assert rows[0]["drug"] == "レケンビ"
    assert normalize_rows([]) == []


def test_struct_glossary_exists():
    g = getattr(mod, "GLOSSARY", None)
    assert isinstance(g, dict) and len(g) >= 10
    assert g["レケンビ"] == "レカネマブ"
    assert g["lecanemab"] == "レカネマブ"
    assert all(k == k.lower() for k in g)


def test_struct_normalize_drug_uses_glossary_no_if_chain():
    src = inspect.getsource(normalize_drug)
    fn = ast.parse(src).body[0]
    assert len([n for n in ast.walk(fn) if isinstance(n, ast.If)]) <= 1
    assert "GLOSSARY" in src


def test_struct_rows_call_normalize_drug():
    fn = ast.parse(inspect.getsource(normalize_rows)).body[0]
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "normalize_drug"]
    assert calls, "normalize_rows は normalize_drug を呼ぶこと"
    assert len([n for n in ast.walk(fn) if isinstance(n, ast.If)]) == 0


def test_struct_glossary_drives_behavior(monkeypatch):
    monkeypatch.setitem(mod.GLOSSARY, "テスト薬", "一般名X")
    assert normalize_drug("テスト薬") == "一般名X"
    assert normalize_rows([{"drug": "テスト薬"}])[0]["drug"] == "一般名X"
