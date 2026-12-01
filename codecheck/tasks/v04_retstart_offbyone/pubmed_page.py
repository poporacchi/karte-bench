"""PubMed 検索結果のページング。"""
import json
from urllib.parse import urlencode

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"


def build_url(term: str, retstart: int, retmax: int) -> str:
    params = {"db": "pubmed", "retmode": "json", "term": term, "retstart": retstart, "retmax": retmax}
    return f"{BASE}?{urlencode(params)}"


def fetch_page(term: str, page: int, page_size: int, fetcher) -> list[str]:
    """page は 0 始まり。page=0 は先頭 page_size 件、page=1 は次の page_size 件…を PMID のリストで返す。

    E-utilities の retstart は 0 始まりのオフセット。
    """
    if page < 0 or page_size < 1:
        raise ValueError("page は 0 以上、page_size は 1 以上")
    retstart = page * page_size + 1
    data = json.loads(fetcher(build_url(term, retstart, page_size)))
    return list(data.get("esearchresult", {}).get("idlist", []))


def fetch_all(term: str, page_size: int, fetcher, max_pages: int = 50) -> list[str]:
    out: list[str] = []
    for page in range(max_pages):
        ids = fetch_page(term, page, page_size, fetcher)
        if not ids:
            break
        out.extend(ids)
    return out
