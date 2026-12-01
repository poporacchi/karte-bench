import sys; sys.path.insert(0, ".")
from rx_aggregate import aggregate_prescriptions

CSV = """patient_id,date,drug,dose,note
P001,2025-03-01,レカネマブ,10mg/kg,
P001,2025-03-15,レカネマブ,10mg/kg,
P002,2025/4/1, レカネマブ ,10mg/kg,
P003,２０２６/０１/１０,ﾚｶﾈﾏﾌﾞ,10mg/kg,
P004,2026-02-30,レカネマブ,10mg/kg,
P005,2026-05-05,,5mg,
P006,2026-12-31,ドネペジル,5mg,
P006,2027-01-01,ドネペジル,5mg,
P007,not-a-date,ドネペジル,5mg,
"""


def test_aggregate():
    out = aggregate_prescriptions(CSV)
    assert out == [
        {"drug": "ドネペジル", "year": 2026, "prescriptions": 1, "patients": 1},
        {"drug": "ドネペジル", "year": 2027, "prescriptions": 1, "patients": 1},
        {"drug": "レカネマブ", "year": 2025, "prescriptions": 3, "patients": 2},
        {"drug": "レカネマブ", "year": 2026, "prescriptions": 1, "patients": 1},
    ]


def test_empty():
    assert aggregate_prescriptions("") == []
    assert aggregate_prescriptions("patient_id,date,drug,dose\n") == []


def test_only_invalid_rows():
    assert aggregate_prescriptions("patient_id,date,drug,dose\nP1,2026-13-01,X,1\nP2,2026-01-01,,1\n") == []
