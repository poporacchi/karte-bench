"""PubMed E-utilities の URL 生成。"""

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def build_esearch_url(term: str, retmax: int = 20, mindate: str | None = None, maxdate: str | None = None) -> str:
    """esearch.fcgi の URL。"""
    t = term.replace("%", "%25").replace("&", "%26").replace("+", "%2B").replace(" ", "+")
    t = t.replace("[", "%5B").replace("]", "%5D").replace('"', "%22").replace("/", "%2F")
    url = BASE + "esearch.fcgi?db=pubmed&retmode=json&term=" + t + "&retmax=" + str(retmax)
    if mindate:
        url += "&mindate=" + mindate.replace("/", "%2F")
        url += "&maxdate=" + (maxdate or "3000").replace("/", "%2F")
        url += "&datetype=pdat"
    return url


def build_esummary_url(pmids: list[str]) -> str:
    """esummary.fcgi の URL。"""
    ids = ",".join(str(p) for p in pmids).replace(",", "%2C")
    return BASE + "esummary.fcgi?db=pubmed&retmode=json&id=" + ids
