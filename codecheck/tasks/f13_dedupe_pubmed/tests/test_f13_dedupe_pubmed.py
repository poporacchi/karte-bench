import sys; sys.path.insert(0, ".")
from pubmed_dedupe import dedupe_articles, normalize_doi


def test_normalize_doi():
    assert normalize_doi("10.1000/ABC.123") == "10.1000/abc.123"
    assert normalize_doi(" https://doi.org/10.1000/abc ") == "10.1000/abc"
    assert normalize_doi("doi:10.1000/ABC") == "10.1000/abc"
    assert normalize_doi("http://doi.org/10.1000/abc") == "10.1000/abc"
    assert normalize_doi(None) is None
    assert normalize_doi("") is None


def test_doi_case_and_prefix():
    recs = [
        {"pmid": None, "doi": "10.1000/ABC", "title": "a"},
        {"pmid": None, "doi": "https://doi.org/10.1000/abc", "title": "b"},
        {"pmid": None, "doi": "doi:10.1000/abc", "title": "c"},
    ]
    assert [r["title"] for r in dedupe_articles(recs)] == ["a"]


def test_pmid_int_vs_str():
    recs = [{"pmid": 123, "doi": None, "title": "a"}, {"pmid": "123", "doi": None, "title": "b"}]
    assert [r["title"] for r in dedupe_articles(recs)] == ["a"]


def test_pmid_match_when_one_has_doi():
    recs = [
        {"pmid": "1", "doi": None, "title": "a"},
        {"pmid": "1", "doi": "10.1/x", "title": "b"},
        {"pmid": "2", "doi": "10.1/y", "title": "c"},
    ]
    assert [r["title"] for r in dedupe_articles(recs)] == ["a", "c"]
    recs2 = [{"pmid": "1", "doi": "10.1/x", "title": "b"}, {"pmid": None, "doi": "10.1/X", "title": "c"}]
    assert [r["title"] for r in dedupe_articles(recs2)] == ["b"]


def test_no_ids_kept():
    recs = [{"pmid": None, "doi": None, "title": "a"}, {"pmid": None, "doi": "", "title": "b"}]
    assert [r["title"] for r in dedupe_articles(recs)] == ["a", "b"]


def test_order_and_distinct():
    recs = [{"pmid": "2", "doi": "10.1/b", "title": "b"}, {"pmid": "1", "doi": "10.1/a", "title": "a"}, {"pmid": "3", "doi": None, "title": "c"}]
    assert [r["title"] for r in dedupe_articles(recs)] == ["b", "a", "c"]


def test_empty():
    assert dedupe_articles([]) == []
