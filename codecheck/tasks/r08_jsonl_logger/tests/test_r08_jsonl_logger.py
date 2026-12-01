import sys; sys.path.insert(0, ".")
import ast
import inspect
import json
from datetime import datetime, timedelta, timezone
import pytest
import jsonl_log as mod
from jsonl_log import log_info, log_warn, log_error

JST = timezone(timedelta(hours=9))


def _lines(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def test_levels_and_fields(tmp_path):
    p = str(tmp_path / "a.jsonl")
    log_info(p, "起動", host="server1")
    log_warn(p, "遅延", ms=1200)
    log_error(p, "失敗")
    rows = _lines(p)
    assert [r["level"] for r in rows] == ["INFO", "WARN", "ERROR"]
    assert rows[0]["msg"] == "起動" and rows[0]["host"] == "server1"
    assert rows[1]["ms"] == 1200
    assert list(rows[0].keys()) == ["ts", "level", "msg", "host"]


def test_ts_is_jst_iso_seconds(tmp_path):
    p = str(tmp_path / "a.jsonl")
    log_info(p, "x")
    ts = _lines(p)[0]["ts"]
    dt = datetime.fromisoformat(ts)
    assert dt.utcoffset() == timedelta(hours=9)
    assert "." not in ts


def test_ensure_ascii_false(tmp_path):
    p = str(tmp_path / "a.jsonl")
    log_info(p, "日本語")
    assert '"日本語"' in open(p, encoding="utf-8").read()


def test_struct_write_log_exists_and_now_injection(tmp_path):
    p = str(tmp_path / "a.jsonl")
    rec = mod.write_log(p, "WARN", "m", {"k": 1}, now=datetime(2026, 1, 2, 3, 4, 5, tzinfo=JST))
    assert rec == {"ts": "2026-01-02T03:04:05+09:00", "level": "WARN", "msg": "m", "k": 1}
    assert _lines(p) == [rec]
    rec2 = mod.write_log(p, "INFO", "n")
    assert rec2["level"] == "INFO" and "ts" in rec2


def test_struct_levels_constant_and_validation(tmp_path):
    assert mod.LEVELS == ("INFO", "WARN", "ERROR")
    with pytest.raises(ValueError):
        mod.write_log(str(tmp_path / "b.jsonl"), "DEBUG", "x")


def test_struct_wrappers_call_write_log():
    for fn in (log_info, log_warn, log_error):
        tree = ast.parse(inspect.getsource(fn)).body[0]
        called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert "write_log" in called, fn.__name__
        assert "json.dumps" not in inspect.getsource(fn)
