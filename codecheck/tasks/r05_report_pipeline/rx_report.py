"""処方 CSV のレポート生成。"""
import csv
import io


def make_report(csv_text: str) -> str:
    """CSV テキストから薬剤別の処方集計レポートを作る。"""
    reader = csv.DictReader(io.StringIO(csv_text))
    counts: dict[str, int] = {}
    patients: dict[str, set] = {}
    for row in reader:
        drug = (row.get("drug") or "").strip()
        if not drug:
            continue
        pid = (row.get("patient_id") or "").strip()
        counts[drug] = counts.get(drug, 0) + 1
        if drug not in patients:
            patients[drug] = set()
        patients[drug].add(pid)
    lines = ["薬剤別処方集計"]
    if not counts:
        lines.append("(データなし)")
        return "\n".join(lines)
    order = sorted(counts, key=lambda d: (-counts[d], d))
    for drug in order:
        lines.append(f"{drug}: 処方 {counts[drug]}件 / 患者 {len(patients[drug])}人")
    return "\n".join(lines)
