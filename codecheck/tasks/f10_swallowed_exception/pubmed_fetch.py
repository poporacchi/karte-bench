"""PubMed esummary の取得。"""
import json

ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


class FetchError(Exception):
    """PubMed からの取得に失敗した。"""


def fetch_summaries(pmids: list[str], fetcher) -> list[dict]:
    """pmids の esummary を取得し {"pmid", "title"} のリストにする。fetcher(url) -> str。"""
    if not pmids:
        return []
    url = f"{ESUMMARY}?db=pubmed&retmode=json&id={','.join(pmids)}"
    try:
        data = json.loads(fetcher(url))
    except Exception:
        return []
    result = data.get("result", {})
    out = []
    for uid in result.get("uids", []):
        item = result.get(uid)
        if not item or "error" in item:
            continue
        out.append({"pmid": uid, "title": item.get("title")})
    return out
