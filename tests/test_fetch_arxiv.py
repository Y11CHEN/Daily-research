from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

from fetcher import arxiv_query, fetch_papers_arxiv

FIXTURE = (Path(__file__).parent / "fixtures" / "arxiv_sample.xml").read_bytes()
GROUPS = [
    {"name": "core", "topic": ["data center"], "context": ["battery backup", "800 V"]},
    {"name": "topology", "topic": ["dual active bridge"], "context": ["battery"]},
]


def test_arxiv_query_format():
    assert arxiv_query(GROUPS[0]) == '(all:"data center") AND (all:"battery backup" OR all:"800 V")'
    assert arxiv_query({"name": "x", "topic": ["a", "b"], "context": []}) == '(all:"a" OR all:"b")'


@patch("fetcher.time.sleep")
@patch("fetcher.requests.get")
def test_fetch_papers_arxiv_filters_by_date_and_dedupes(mock_get, mock_sleep):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    papers = fetch_papers_arxiv(GROUPS, lookback_days=3, today=date(2026, 12, 9))
    assert len(papers) == 1
    p = papers[0]
    assert p["doi"] == "arxiv:2612.01234"
    assert p["title"] == "Supercapacitor Backup for 800 V AI Data Centers"
    assert p["abstract"] == "We study a capacitor backup unit. It smooths GPU power swings."
    assert p["venue"] == "arXiv"
    assert p["year"] == 2026
    assert p["citation_count"] == 0
    assert p["url"] == "https://arxiv.org/abs/2612.01234"
    assert p["published"] == "2026-12-08"
    assert mock_get.call_count == 2


@patch("fetcher.time.sleep")
@patch("fetcher.requests.get")
def test_fetch_papers_arxiv_sends_user_agent(mock_get, mock_sleep):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    fetch_papers_arxiv(GROUPS[:1], lookback_days=3, today=date(2026, 12, 9))
    assert mock_get.call_args.kwargs["headers"]["User-Agent"] == "research-daily/1.0"


@patch("fetcher.time.sleep")
@patch("fetcher.requests.get")
def test_fetch_papers_arxiv_survives_errors(mock_get, mock_sleep):
    mock_get.side_effect = Exception("timeout")
    assert fetch_papers_arxiv(GROUPS, lookback_days=3, today=date(2026, 12, 9)) == []
