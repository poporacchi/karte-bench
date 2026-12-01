import sys; sys.path.insert(0, ".")
from esummary import parse_esummary

DATA = {
    "header": {"type": "esummary", "version": "0.3"},
    "result": {
        "uids": ["40000001", "40000002", "40000003", "40000004"],
        "40000001": {
            "uid": "40000001",
            "pubdate": "2026 Mar 5",
            "source": "Lancet Neurol",
            "title": "Real-world outcomes of lecanemab in Japan.",
            "authors": [
                {"name": "Tanaka K", "authtype": "Author"},
                {"name": "Suzuki M", "authtype": "Author"},
                {"name": "J-ADNI Study Group", "authtype": "CollectiveName"},
            ],
            "articleids": [
                {"idtype": "pubmed", "value": "40000001"},
                {"idtype": "doi", "value": "10.1016/S1474-4422(26)00001-1"},
                {"idtype": "pii", "value": "S1474-4422(26)00001-1"},
            ],
        },
        "40000002": {
            "uid": "40000002",
            "pubdate": "2025",
            "source": "Neurology",
            "title": "Donanemab ARIA monitoring.",
            "authors": [],
            "articleids": [{"idtype": "pubmed", "value": "40000002"}],
        },
        "40000003": {"uid": "40000003", "error": "cannot get document summary"},
        "40000004": {
            "uid": "40000004",
            "pubdate": "Spring 2024",
            "title": "No journal here",
        },
    },
}


def test_order_and_fields():
    out = parse_esummary(DATA)
    assert [o["pmid"] for o in out] == ["40000001", "40000002", "40000004"]
    a = out[0]
    assert a["title"] == "Real-world outcomes of lecanemab in Japan."
    assert a["journal"] == "Lancet Neurol"
    assert a["year"] == 2026
    assert a["doi"] == "10.1016/S1474-4422(26)00001-1"
    assert a["authors"] == ["Tanaka K", "Suzuki M"]


def test_missing_doi_and_year_only():
    b = parse_esummary(DATA)[1]
    assert b["doi"] is None
    assert b["year"] == 2025
    assert b["authors"] == []


def test_missing_fields_none():
    c = parse_esummary(DATA)[2]
    assert c["journal"] is None
    assert c["year"] is None
    assert c["doi"] is None
    assert c["authors"] == []


def test_empty_inputs():
    assert parse_esummary({}) == []
    assert parse_esummary({"result": {}}) == []
    assert parse_esummary({"result": {"uids": []}}) == []


def test_uid_without_entry_skipped():
    assert parse_esummary({"result": {"uids": ["1", "2"], "2": {"title": "t", "pubdate": "2020 Jan"}}}) == [
        {"pmid": "2", "title": "t", "journal": None, "year": 2020, "doi": None, "authors": []}
    ]
