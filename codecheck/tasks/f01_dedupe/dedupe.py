def dedupe_patients(rows):
    """rows: [{"id": str, "date": "YYYY/M/D", ...}]"""
    best = {}
    for r in rows:
        if r["id"] not in best or r["date"] > best[r["id"]]["date"]:
            best[r["id"]] = r
    return list(best.values())
