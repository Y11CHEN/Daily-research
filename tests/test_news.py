from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

from news import fetch_news, google_news_url


import pytest


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr("news.time.sleep", lambda s: None)

FIXTURE = (Path(__file__).parent / "fixtures" / "google_news_sample.xml").read_bytes()
KEYWORDS = ["800 vdc", "supercapacitor", "hvdc", "battery backup"]
TODAY = date(2026, 12, 9)


def test_google_news_url():
    url = google_news_url('"800 VDC" data center', 2)
    assert url.startswith("https://news.google.com/rss/search?q=")
    assert "when%3A2d" in url
    assert url.endswith("&hl=en-US&gl=US&ceid=US:en")


@patch("news.requests.get")
def test_fetch_news_filters_keywords_and_dates(mock_get):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    items = fetch_news(["q"], {}, KEYWORDS, lookback_days=2, today=TODAY)
    titles = [i["title"] for i in items]
    assert titles == [
        "NVIDIA details 800 VDC power architecture - DCD",
        "Supercapacitor shelf for AI racks",
    ]
    first = items[0]
    assert first["url"] == "https://news.google.com/rss/articles/abc123"
    assert first["source"] == "DatacenterDynamics"
    assert first["published"] == "2026-12-08"
    assert "<a" not in first["summary"]
    assert "800 VDC rack power" in first["summary"]


@patch("news.requests.get")
def test_fetch_news_keeps_items_without_date(mock_get):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    items = fetch_news(["q"], {}, KEYWORDS, lookback_days=2, today=TODAY)
    undated = [i for i in items if i["title"] == "Supercapacitor shelf for AI racks"][0]
    assert undated["published"] == ""
    assert undated["source"] == "Google News"


@patch("news.requests.get")
def test_fetch_news_uses_feed_name_and_dedupes_by_url(mock_get):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    items = fetch_news(["q1", "q2"], {"DCD": "https://example.com/rss"}, KEYWORDS, 2, today=TODAY)
    assert len(items) == 2
    assert mock_get.call_count == 3


@patch("news.requests.get")
def test_fetch_news_fixed_feed_source_name(mock_get):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    items = fetch_news([], {"DCD": "https://example.com/rss"}, KEYWORDS, 2, today=TODAY)
    undated = [i for i in items if i["title"] == "Supercapacitor shelf for AI racks"][0]
    assert undated["source"] == "DCD"


@patch("news.requests.get")
def test_fetch_news_survives_errors(mock_get):
    mock_get.side_effect = Exception("boom")
    assert fetch_news(["q"], {"DCD": "https://example.com/rss"}, KEYWORDS, 2, today=TODAY) == []


GN_SUFFIX = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Google News</title>
<item>
  <title>An introduction to 800VDC in the data center - Data Center Dynamics</title>
  <link>https://news.google.com/rss/articles/xyz</link>
  <pubDate>Mon, 07 Dec 2026 09:00:00 GMT</pubDate>
  <description>800VDC explained.</description>
  <source url="https://www.datacenterdynamics.com">Data Center Dynamics</source>
</item>
</channel></rss>"""


@patch("news.requests.get")
def test_google_news_title_drops_publisher_suffix(mock_get):
    mock_get.return_value = MagicMock(content=GN_SUFFIX, status_code=200)
    items = fetch_news(["q"], {}, ["800vdc"], 2, today=TODAY)
    assert items[0]["title"] == "An introduction to 800VDC in the data center"
    assert items[0]["source"] == "Data Center Dynamics"


@patch("news.time.sleep")
@patch("news.requests.get")
def test_fetch_news_pauses_between_requests(mock_get, mock_sleep):
    mock_get.return_value = MagicMock(content=FIXTURE, status_code=200)
    fetch_news(["q1", "q2"], {"DCD": "https://example.com/rss"}, KEYWORDS, 2, today=TODAY)
    assert mock_sleep.call_count == 2
