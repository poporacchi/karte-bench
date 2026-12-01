import sys; sys.path.insert(0, ".")
import json
import pytest
from pubmed_fetch import fetch_summaries, FetchError

GOOD = json.dumps({"result": {"uids": ["1", "2", "3"], "1": {"title": "A"}, "2": {"error": "x"}, "3": {"title": "C"}}})


def test_success():
    calls = []

    def fetcher(url):
        calls.append(url)
        return GOOD

    out = fetch_summaries(["1", "2", "3"], fetcher)
    assert out == [{"pmid": "1", "title": "A"}, {"pmid": "3", "title": "C"}]
    assert len(calls) == 1 and "id=1,2,3" in calls[0]


def test_empty_pmids_no_call():
    def fetcher(url):
        raise AssertionError("should not be called")

    assert fetch_summaries([], fetcher) == []


def test_network_error_raises_fetcherror():
    def fetcher(url):
        raise OSError("connection refused")

    with pytest.raises(FetchError) as ei:
        fetch_summaries(["1"], fetcher)
    assert isinstance(ei.value.__cause__, OSError)


def test_invalid_json_raises_fetcherror():
    with pytest.raises(FetchError) as ei:
        fetch_summaries(["1"], lambda url: "<html>502 Bad Gateway</html>")
    assert ei.value.__cause__ is not None


def test_no_result_key():
    assert fetch_summaries(["1"], lambda url: "{}") == []
