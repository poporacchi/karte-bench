import sys; sys.path.insert(0, ".")
from rx_group import group_patients_by_drug, add_tags


def test_group_independent_calls():
    a = group_patients_by_drug([{"drug": "レカネマブ", "patient_id": "P1"}, {"drug": "レカネマブ", "patient_id": "P2"}])
    b = group_patients_by_drug([{"drug": "ドネペジル", "patient_id": "P3"}])
    assert a == {"レカネマブ": ["P1", "P2"]}
    assert b == {"ドネペジル": ["P3"]}


def test_group_empty_twice():
    assert group_patients_by_drug([]) == {}
    group_patients_by_drug([{"drug": "X", "patient_id": "P9"}])
    assert group_patients_by_drug([]) == {}


def test_add_tags_does_not_mutate_input():
    memo = {"text": "頭痛", "tags": ["外来"]}
    out = add_tags(memo, ["要再診"])
    assert out["tags"] == ["外来", "要再診"]
    assert memo["tags"] == ["外来"]


def test_add_tags_default_independent():
    m1 = add_tags({"text": "a"})
    m1["tags"].append("leak")
    m2 = add_tags({"text": "b"})
    assert m2["tags"] == []
    m3 = add_tags({"text": "c"}, ["x"])
    assert m3["tags"] == ["x"]
    assert add_tags({"text": "d"})["tags"] == []
