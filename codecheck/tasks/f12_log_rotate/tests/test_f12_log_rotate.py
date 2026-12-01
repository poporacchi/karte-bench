import sys; sys.path.insert(0, ".")
import json
import os
from jsonl_rotate import rotate, append_jsonl


def _setup(tmp_path, gens):
    p = tmp_path / "app.jsonl"
    p.write_text("cur\n")
    for i in range(1, gens + 1):
        (tmp_path / f"app.jsonl.{i}").write_text(f"gen{i}\n")
    return str(p)


def _read(path):
    return open(path).read() if os.path.exists(path) else None


def test_rotate_with_all_generations(tmp_path):
    p = _setup(tmp_path, 3)
    rotate(p, backups=3)
    assert _read(p) is None
    assert _read(p + ".1") == "cur\n"
    assert _read(p + ".2") == "gen1\n"
    assert _read(p + ".3") == "gen2\n"
    assert not os.path.exists(p + ".4")


def test_rotate_with_gap(tmp_path):
    p = _setup(tmp_path, 1)
    (tmp_path / "app.jsonl.3").write_text("gen3\n")
    rotate(p, backups=3)
    assert _read(p + ".1") == "cur\n"
    assert _read(p + ".2") == "gen1\n"
    assert _read(p + ".3") is None


def test_rotate_first_time(tmp_path):
    p = str(tmp_path / "app.jsonl")
    open(p, "w").write("x\n")
    rotate(p, backups=2)
    assert _read(p) is None
    assert _read(p + ".1") == "x\n"
    assert _read(p + ".2") is None


def test_rotate_missing_noop(tmp_path):
    p = str(tmp_path / "none.jsonl")
    rotate(p)
    assert os.listdir(tmp_path) == []


def test_append_triggers_rotate(tmp_path):
    p = str(tmp_path / "app.jsonl")
    append_jsonl(p, {"msg": "一"}, max_bytes=20, backups=2)
    append_jsonl(p, {"msg": "二"}, max_bytes=20, backups=2)
    append_jsonl(p, {"msg": "三"}, max_bytes=20, backups=2)
    append_jsonl(p, {"msg": "四"}, max_bytes=20, backups=2)
    assert [json.loads(l)["msg"] for l in open(p, encoding="utf-8")] == ["四"]
    assert [json.loads(l)["msg"] for l in open(p + ".1", encoding="utf-8")] == ["三"]
    assert [json.loads(l)["msg"] for l in open(p + ".2", encoding="utf-8")] == ["二"]
    assert not os.path.exists(p + ".3")


def test_append_ensure_ascii_false(tmp_path):
    p = str(tmp_path / "a.jsonl")
    append_jsonl(p, {"msg": "日本語"})
    assert open(p, encoding="utf-8").read() == '{"msg": "日本語"}\n'
