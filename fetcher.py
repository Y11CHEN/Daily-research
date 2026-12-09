import datetime
import logging
import re
import time
import feedparser
import requests
from config import IEEE_API_BASE, VENUES, QUERY_GROUPS, USER_AGENT

logger = logging.getLogger(__name__)

_HEADERS = {"User-Agent": USER_AGENT}

_SECRET_PARAM = re.compile(r"((?:api_?key|key|token|password)=)[^&\s'\"]+", re.IGNORECASE)


def redact(text: str) -> str:
    """Hide secret query parameters (e.g. apikey=...) in messages that may be published."""
    return _SECRET_PARAM.sub(r"\1***", str(text))


def group_query(group: dict) -> str:
    topic = " OR ".join(f'"{k}"' for k in group["topic"])
    context = group.get("context") or []
    if context:
        ctx = " OR ".join(f'"{k}"' for k in context)
        return f"({topic}) AND ({ctx})"
    return f"({topic})"


def fetch_papers_ieee(start_date: str, end_date: str, api_key: str) -> list[dict]:
    """Fetch papers from IEEE Xplore for every query group x venue."""
    all_papers: list[dict] = []
    seen_dois: set[str] = set()
    failures: dict[str, list[str]] = {}

    for group in QUERY_GROUPS:
        query = group_query(group)
        for abbrev, pub_title in VENUES.items():
            start_record = 1
            while True:
                try:
                    params = {
                        "apikey": api_key,
                        "querytext": query,
                        "publication_title": pub_title,
                        "start_date": start_date,
                        "end_date": end_date,
                        "start_record": start_record,
                        "max_records": 200,
                        "sort_field": "article_number",
                        "sort_order": "desc",
                    }
                    resp = requests.get(IEEE_API_BASE, params=params, headers=_HEADERS, timeout=30)
                    resp.raise_for_status()
                    data = resp.json()
                    articles = data.get("articles", [])
                    for a in articles:
                        doi = a.get("doi", "").strip()
                        if not doi or doi in seen_dois:
                            continue
                        seen_dois.add(doi)
                        all_papers.append({
                            "doi": doi,
                            "title": a.get("title", ""),
                            "abstract": a.get("abstract", ""),
                            "venue": abbrev,
                            "year": int(a.get("publication_year", 0)),
                            "citation_count": 0,
                            "url": f"https://doi.org/{doi}",
                            "published": "",
                        })
                    total = int(data.get("total_records", len(articles)))
                    if start_record + len(articles) - 1 >= total or not articles:
                        break
                    start_record += len(articles)
                except Exception as e:
                    status = getattr(getattr(e, "response", None), "status_code", None)
                    reason = f"HTTP {status}" if status else redact(e)
                    failures.setdefault(reason, []).append(f'{group["name"]}/{abbrev}')
                    break

    for reason, labels in failures.items():
        logger.error("IEEE Xplore fetch failed (%s) for %d queries: %s", reason, len(labels), ", ".join(labels))
    return all_papers


_SS_BASE = "https://api.semanticscholar.org/graph/v1/paper"


def enrich_with_semantic_scholar(papers: list[dict]) -> list[dict]:
    """Adds citation_count to each paper by querying Semantic Scholar. Mutates in place."""
    for paper in papers:
        doi = paper.get("doi", "")
        if not doi:
            continue
        try:
            resp = requests.get(f"{_SS_BASE}/DOI:{doi}", params={"fields": "citationCount"}, headers=_HEADERS, timeout=15)
            if resp.status_code == 200:
                paper["citation_count"] = resp.json().get("citationCount", 0)
            elif resp.status_code == 404:
                resp2 = requests.get(
                    f"{_SS_BASE}/search",
                    params={"query": paper["title"], "fields": "citationCount", "limit": 1},
                    headers=_HEADERS,
                    timeout=15,
                )
                if resp2.status_code == 200:
                    data = resp2.json().get("data", [])
                    if data:
                        paper["citation_count"] = data[0].get("citationCount", 0)
            time.sleep(0.1)
        except Exception as e:
            logger.warning("Semantic Scholar lookup failed for %s: %s", doi, e)
    return papers


_ARXIV_API_BASE = "https://export.arxiv.org/api/query"


def arxiv_query(group: dict) -> str:
    topic = " OR ".join(f'all:"{k}"' for k in group["topic"])
    context = group.get("context") or []
    if context:
        ctx = " OR ".join(f'all:"{k}"' for k in context)
        return f"({topic}) AND ({ctx})"
    return f"({topic})"


def fetch_papers_arxiv(
    query_groups: list[dict],
    lookback_days: int,
    today: datetime.date | None = None,
) -> list[dict]:
    """Fetch recent papers from arXiv for each query group."""
    today = today or datetime.date.today()
    cutoff = today - datetime.timedelta(days=lookback_days)
    all_papers: list[dict] = []
    seen_ids: set[str] = set()

    for i, group in enumerate(query_groups):
        if i > 0:
            time.sleep(3)
        try:
            resp = requests.get(
                _ARXIV_API_BASE,
                params={
                    "search_query": arxiv_query(group),
                    "sortBy": "submittedDate",
                    "sortOrder": "descending",
                    "max_results": 50,
                },
                headers={"User-Agent": USER_AGENT},
                timeout=30,
            )
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
            for entry in feed.entries:
                pp = entry.get("published_parsed")
                if pp:
                    pub_date = datetime.date(pp.tm_year, pp.tm_mon, pp.tm_mday)
                else:
                    pub_str = entry.get("published", "")[:10]
                    if not pub_str:
                        continue
                    try:
                        pub_date = datetime.date.fromisoformat(pub_str)
                    except ValueError:
                        continue
                if pub_date < cutoff:
                    continue

                raw_id = entry.get("id", "")
                if "/abs/" not in raw_id:
                    continue
                arxiv_id = re.sub(r"v\d+$", "", raw_id.split("/abs/", 1)[1].strip())
                if not arxiv_id or arxiv_id in seen_ids:
                    continue
                seen_ids.add(arxiv_id)

                title = re.sub(r"\s+", " ", entry.get("title", "")).strip()
                abstract = re.sub(r"\s+", " ", entry.get("summary", "")).strip()
                all_papers.append({
                    "doi": f"arxiv:{arxiv_id}",
                    "title": title,
                    "abstract": abstract,
                    "venue": "arXiv",
                    "year": pub_date.year,
                    "citation_count": 0,
                    "url": f"https://arxiv.org/abs/{arxiv_id}",
                    "published": pub_date.isoformat(),
                })
        except Exception as e:
            logger.error("arXiv fetch failed for %s: %s", group["name"], e)

    return all_papers
