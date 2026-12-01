import sys; sys.path.insert(0, ".")
import ast
import inspect
import rx_report as mod
from rx_report import make_report

CSV = """patient_id,date,drug,dose
P001,2026-01-05,レカネマブ,10mg/kg
P001,2026-01-19,レカネマブ,10mg/kg
P002,2026-01-06, ドネペジル ,5mg
P003,2026-01-07,レカネマブ,10mg/kg
P004,2026-01-08,,5mg
P005,2026-01-09,メマンチン,20mg
"""

EXPECTED = "薬剤別処方集計\nレカネマブ: 処方 3件 / 患者 2人\nドネペジル: 処方 1件 / 患者 1人\nメマンチン: 処方 1件 / 患者 1人"


def test_make_report():
    assert make_report(CSV) == EXPECTED


def test_make_report_empty():
    assert make_report("patient_id,date,drug,dose\n") == "薬剤別処方集計\n(データなし)"
    assert make_report("patient_id,date,drug,dose\nP1,2026-01-01,,1\n") == "薬剤別処方集計\n(データなし)"


def test_struct_functions_exist():
    for name in ("load_rows", "aggregate", "render"):
        assert callable(getattr(mod, name, None)), name


def test_struct_load_rows():
    rows = mod.load_rows(CSV)
    assert len(rows) == 5
    assert rows[2]["drug"] == "ドネペジル" and rows[2]["patient_id"] == "P002"
    assert mod.load_rows("patient_id,date,drug,dose\n") == []


def test_struct_aggregate_and_render():
    agg = mod.aggregate(mod.load_rows(CSV))
    assert agg == {
        "レカネマブ": {"prescriptions": 3, "patients": 2},
        "ドネペジル": {"prescriptions": 1, "patients": 1},
        "メマンチン": {"prescriptions": 1, "patients": 1},
    }
    assert mod.render(agg) == EXPECTED
    assert mod.render({}) == "薬剤別処方集計\n(データなし)"


def test_struct_make_report_composes():
    fn = ast.parse(inspect.getsource(make_report)).body[0]
    called = {n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert {"load_rows", "aggregate", "render"} <= called
