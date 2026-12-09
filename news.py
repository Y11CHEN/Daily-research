import datetime
import html
import logging
import re
import time
import urllib.parse

import feedparser
import requests

from config import USER_AGENT

logger = logging.getLogger(__name__)

_REQUEST_GAP_S = 1.0  # be polite to Google News between queries


def google_news_url(query: str, lookback_days: int) -> str:
    encoded = urllib.parse.quote_plus(f"{query} when:{lookback_days}d")
    return f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"


def _clean_summary(raw: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", text).strip()[:500]


def _entry_source(entry, fixed_source: str | None) -> str:
    if fixed_source is not None:
        return fixed_source
    src = entry.get("source")
    if src:
        title = src.get("title") if isinstance(src, dict) else getattr(src, "title", None)
        if title and title.strip():
            return title.strip()
    return "Google News"


def _parse_entries(entries, fixed_source: str | None, cutoff: datetime.date,
                   lower_keywords: list[str], seen_urls: set[str]) -> list[dict]:
    items: list[dict] = []
    for entry in entries:
        parsed_time = entry.get("published_parsed") or entry.get("updated_parsed")
        if parsed_time:
            pub_date = datetime.date(parsed_time.tm_year, parsed_time.tm_mon, parsed_time.tm_mday)
            if pub_date < cutoff:
                continue
            published = pub_date.isoformat()
        else:
            published = ""

        title = html.unescape(re.sub(r"\s+", " ", entry.get("title") or "").strip())
        summary = _clean_summary(entry.get("summary") or entry.get("description") or "")

        haystack = f"{title} {summary}".lower()
        if not any(kw in haystack for kw in lower_keywords):
            continue

        link = (entry.get("link") or "").strip()
        if not link or link in seen_urls:
            continue
        seen_urls.add(link)

        source = _entry_source(entry, fixed_source)
        suffix = f" - {source}"
        if fixed_source is None and title.endswith(suffix) and len(title) > len(suffix):
            title = title[: -len(suffix)].rstrip()

        items.append({
            "url": link,
            "title": title,
            "summary": summary,
            "source": source,
            "published": published,
        })
    return items


def fetch_news(
    queries: list[str],
    feeds: dict[str, str],
    keywords: list[str],
    lookback_days: int,
    today: datetime.date | None = None,
) -> list[dict]:
    """Fetch industrial news from Google News RSS queries and fixed RSS feeds."""
    today = today or datetime.date.today()
    cutoff = today - datetime.timedelta(days=lookback_days)
    lower_keywords = [kw.lower() for kw in keywords]

    sources: list[tuple[str, str, str | None]] = [
        (query, google_news_url(query, lookback_days), None) for query in queries
    ] + [
        (name, url, name) for name, url in feeds.items()
    ]

    items: list[dict] = []
    seen_urls: set[str] = set()

    for n, (label, url, fixed_source) in enumerate(sources):
        if n:
            time.sleep(_REQUEST_GAP_S)
        try:
            resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
            items.extend(_parse_entries(feed.entries, fixed_source, cutoff, lower_keywords, seen_urls))
        except Exception as e:
            logger.error("News fetch failed for %s: %s", label, e)

    return items
