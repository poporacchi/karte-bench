"""処方 CSV の集計。"""


def aggregate_prescriptions(csv_text: str) -> list[dict]:
    """patient_id,date,drug,dose の CSV を薬剤×年で集計し、(drug, year) 昇順のリストを返す。"""
    raise NotImplementedError
