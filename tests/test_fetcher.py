import pytest
from unittest.mock import patch, MagicMock
from fetcher import fetch_papers_ieee, group_query

MOCK_IEEE_RESPONSE = {
    "total_records": 2,
    "articles": [
        {
            "doi": "10.1109/TPEL.2024.001",
            "title": "Switched-Capacitor Converter for 48V Data Center",
            "abstract": "This paper proposes a 2-phase SC converter...",
            "publication_title": "IEEE Transactions on Power Electronics",
            "publication_year": 2024,
        },
        {
            "doi": "10.1109/TIE.2024.002",
            "title": "Resonant SC Topology for Server Rack",
            "abstract": "We present a resonant SC converter...",
            "publication_title": "IEEE Transactions on Industrial Electronics",
            "publication_year": 2024,
        },
    ],
}


@patch("fetcher.requests.get")
def test_fetch_papers_ieee_returns_papers(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = MOCK_IEEE_RESPONSE
    mock_get.return_value = mock_resp

    papers = fetch_papers_ieee(start_date="20240101", end_date="20240108", api_key="test-key")
    assert len(papers) == 2
    assert papers[0]["doi"] == "10.1109/TPEL.2024.001"
    assert papers[0]["venue"] == "TPEL"
    assert papers[1]["venue"] == "TPEL"


@patch("fetcher.requests.get")
def test_fetch_papers_ieee_handles_empty(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"total_records": 0, "articles": []}
    mock_get.return_value = mock_resp

    papers = fetch_papers_ieee(start_date="20240101", end_date="20240108", api_key="test-key")
    assert papers == []


@patch("fetcher.requests.get")
def test_fetch_papers_ieee_handles_api_error(mock_get):
    mock_get.side_effect = Exception("Connection timeout")
    papers = fetch_papers_ieee(start_date="20240101", end_date="20240108", api_key="test-key")
    assert papers == []


def test_group_query_builds_and_of_ors():
    q = group_query({"name": "g", "topic": ["a", "b c"], "context": ["d"]})
    assert q == '("a" OR "b c") AND ("d")'


def test_group_query_without_context():
    assert group_query({"name": "g", "topic": ["a"], "context": []}) == '("a")'


@patch("fetcher.requests.get")
def test_fetch_papers_ieee_queries_every_group_and_venue(mock_get):
    import config
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"total_records": 0, "articles": []}
    mock_get.return_value = mock_resp
    fetch_papers_ieee("20261101", "20261209", "k")
    assert mock_get.call_count == len(config.QUERY_GROUPS) * len(config.VENUES)


@patch("fetcher.requests.get")
def test_fetch_papers_ieee_adds_url_and_published(mock_get):
    mock_resp = MagicMock()
    mock_resp.json.return_value = MOCK_IEEE_RESPONSE
    mock_get.return_value = mock_resp
    papers = fetch_papers_ieee("20240101", "20240108", "k")
    assert papers[0]["url"] == "https://doi.org/10.1109/TPEL.2024.001"
    assert papers[0]["published"] == ""


from fetcher import enrich_with_semantic_scholar


@patch("fetcher.requests.get")
def test_enrich_adds_citation_count(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"citationCount": 12}
    mock_get.return_value = mock_resp

    papers = [{"doi": "10.1109/TPEL.2024.001", "title": "SC Converter", "citation_count": 0}]
    enriched = enrich_with_semantic_scholar(papers)
    assert enriched[0]["citation_count"] == 12


@patch("fetcher.requests.get")
def test_enrich_handles_not_found(mock_get):
    not_found = MagicMock()
    not_found.status_code = 404
    fallback = MagicMock()
    fallback.status_code = 200
    fallback.json.return_value = {"data": []}
    mock_get.side_effect = [not_found, fallback]

    papers = [{"doi": "10.1109/TPEL.2024.999", "title": "Unknown Paper", "citation_count": 0}]
    enriched = enrich_with_semantic_scholar(papers)
    assert enriched[0]["citation_count"] == 0


def test_redact_hides_api_keys():
    from fetcher import redact
    msg = "403 for url: https://x/api?apikey=SECRET123&querytext=a&key=K2"
    out = redact(msg)
    assert "SECRET123" not in out and "K2" not in out
    assert "apikey=***" in out and "querytext=a" in out


@patch("fetcher.requests.get")
def test_ieee_error_log_has_no_api_key(mock_get, caplog):
    import requests as rq
    resp = MagicMock(status_code=403)
    err = rq.HTTPError("403 Client Error: Forbidden for url: https://ieee/api?apikey=SECRET123", response=resp)
    mock_get.return_value = MagicMock(raise_for_status=MagicMock(side_effect=err))
    fetch_papers_ieee("20240101", "20240108", "SECRET123")
    assert "SECRET123" not in caplog.text
    assert "HTTP 403" in caplog.text


@patch("fetcher.requests.get")
def test_ieee_failures_are_summarised_in_one_line(mock_get, caplog):
    import config
    mock_get.side_effect = Exception("timeout")
    fetch_papers_ieee("20240101", "20240108", "k")
    lines = [r for r in caplog.records if r.levelname == "ERROR"]
    assert len(lines) == 1
    assert f"for {len(config.QUERY_GROUPS) * len(config.VENUES)} queries" in lines[0].getMessage()
