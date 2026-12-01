import sys; sys.path.insert(0, ".")
from dedupe import dedupe_patients
def test_latest():
    rows = [{"id":"A","date":"2026/9/1"},{"id":"A","date":"2026/10/2"},{"id":"B","date":"2026/1/5"}]
    out = {r["id"]: r["date"] for r in dedupe_patients(rows)}
    assert out == {"A":"2026/10/2","B":"2026/1/5"}
