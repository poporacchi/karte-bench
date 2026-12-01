import sys; sys.path.insert(0, ".")
import ast
import inspect
from urllib.parse import urlsplit, parse_qs
import pubmed_url as mod
from pubmed_url import build_esearch_url, build_esummary_url


def _q(url):
    parts = urlsplit(url)
    return parts.scheme + "://" + parts.netloc + parts.path, {k: v[0] for k, v in parse_qs(parts.query, keep_blank_values=True).items()}


def test_esearch_basic():
    base, q = _q(build_esearch_url('lecanemab AND "real world"[tiab]', retmax=50))
    assert base == "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    assert q == {"db": "pubmed", "retmode": "json", "term": 'lecanemab AND "real world"[tiab]', "retmax": "50"}


def test_esearch_dates():
    _, q = _q(build_esearch_url("donanemab", mindate="2024/01/01"))
    assert q["mindate"] == "2024/01/01" and q["maxdate"] == "3000" and q["datetype"] == "pdat"
    _, q2 = _q(build_esearch_url("donanemab", mindate="2024/01/01", maxdate="2026/12/31"))
    assert q2["maxdate"] == "2026/12/31"
    _, q3 = _q(build_esearch_url("donanemab"))
    assert "mindate" not in q3 and "datetype" not in q3


def test_esearch_special_chars():
    _, q = _q(build_esearch_url("A&B + C% / D"))
    assert q["term"] == "A&B + C% / D"


def test_esummary():
    base, q = _q(build_esummary_url(["40000001", 40000002]))
    assert base == "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    assert q == {"db": "pubmed", "retmode": "json", "id": "40000001,40000002"}


def test_struct_build_url_helper():
    assert callable(getattr(mod, "_build_url", None))
    url = mod._build_url("efetch.fcgi", {"db": "pubmed", "id": "1", "skip": None})
    base, q = _q(url)
    assert base.endswith("/efetch.fcgi")
    assert q == {"db": "pubmed", "id": "1"}


def test_struct_uses_urlencode():
    src = inspect.getsource(mod)
    names = {n.id for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Attribute)}
    assert "urlencode" in names
    assert ".replace(" not in inspect.getsource(build_esearch_url)


def test_struct_builders_call_helper():
    for fn in (build_esearch_url, build_esummary_url):
        tree = ast.parse(inspect.getsource(fn)).body[0]
        called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert "_build_url" in called, fn.__name__
