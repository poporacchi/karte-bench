import sys; sys.path.insert(0, ".")
from csv_load import load_rows, count_by_drug

CONTENT = "patient_id,date,drug\nP001,2026-01-05,レカネマブ\nP002,2026-01-06,ドネペジル\nP003,2026-01-07,レカネマブ\n"
EXPECTED = [
    {"patient_id": "P001", "date": "2026-01-05", "drug": "レカネマブ"},
    {"patient_id": "P002", "date": "2026-01-06", "drug": "ドネペジル"},
    {"patient_id": "P003", "date": "2026-01-07", "drug": "レカネマブ"},
]


def _write(tmp_path, name, data: bytes):
    p = tmp_path / name
    p.write_bytes(data)
    return str(p)


def test_utf8(tmp_path):
    p = _write(tmp_path, "a.csv", CONTENT.encode("utf-8"))
    assert load_rows(p) == EXPECTED


def test_utf8_bom(tmp_path):
    p = _write(tmp_path, "b.csv", CONTENT.encode("utf-8-sig"))
    rows = load_rows(p)
    assert rows == EXPECTED
    assert list(rows[0].keys()) == ["patient_id", "date", "drug"]


def test_cp932(tmp_path):
    p = _write(tmp_path, "c.csv", CONTENT.replace("\n", "\r\n").encode("cp932"))
    assert load_rows(p) == EXPECTED


def test_count_by_drug_all_encodings(tmp_path):
    for enc in ("utf-8", "utf-8-sig", "cp932"):
        p = _write(tmp_path, f"{enc}.csv", CONTENT.encode(enc))
        assert count_by_drug(p) == {"レカネマブ": 2, "ドネペジル": 1}


def test_header_only(tmp_path):
    p = _write(tmp_path, "h.csv", "patient_id,date,drug\n".encode("utf-8-sig"))
    assert load_rows(p) == []
    assert count_by_drug(p) == {}
