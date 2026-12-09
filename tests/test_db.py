import sqlite3
import pytest
from datetime import datetime
from db import (init_db, insert_papers, get_known_dois, get_recent_papers,
                insert_news, get_known_urls, get_known_titles, normalize_title, count_news)


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    init_db(c)
    yield c
    c.close()


def test_init_creates_table(conn):
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='papers'")
    assert cursor.fetchone() is not None


def test_insert_and_get_known_dois(conn):
    papers = [
        {"doi": "10.1109/TPEL.2024.001", "title": "Paper A", "abstract": "...", "venue": "TPEL", "year": 2024, "citation_count": 3},
        {"doi": "10.1109/TPEL.2024.002", "title": "Paper B", "abstract": "...", "venue": "TPEL", "year": 2024, "citation_count": 0},
    ]
    insert_papers(conn, papers)
    dois = get_known_dois(conn)
    assert "10.1109/TPEL.2024.001" in dois
    assert "10.1109/TPEL.2024.002" in dois


def test_insert_ignores_duplicates(conn):
    paper = {"doi": "10.1109/TPEL.2024.001", "title": "Paper A", "abstract": "...", "venue": "TPEL", "year": 2024, "citation_count": 0}
    insert_papers(conn, [paper])
    insert_papers(conn, [paper])
    dois = get_known_dois(conn)
    assert len([d for d in dois if d == "10.1109/TPEL.2024.001"]) == 1


def test_get_recent_papers(conn):
    current_year = datetime.now().year
    papers = [
        {"doi": "10.1109/TPEL.2024.001", "title": "Recent Paper", "abstract": "SC for DC", "venue": "TPEL", "year": current_year, "citation_count": 3},
        {"doi": "10.1109/TPEL.2020.001", "title": "Old Paper", "abstract": "Old work", "venue": "TPEL", "year": current_year - 5, "citation_count": 50},
    ]
    insert_papers(conn, papers)
    recent = get_recent_papers(conn, years=2)
    dois = [p["doi"] for p in recent]
    assert "10.1109/TPEL.2024.001" in dois
    assert "10.1109/TPEL.2020.001" not in dois


def test_normalize_title():
    assert normalize_title("A 800-V  DAB: Design!") == "a800vdabdesign"


def test_insert_papers_fills_missing_url(conn):
    insert_papers(conn, [{"doi": "d1", "title": "T", "abstract": "", "venue": "TPEL", "year": 2026, "citation_count": 0}])
    row = conn.execute("SELECT url, published FROM papers WHERE doi='d1'").fetchone()
    assert row == ("", "")


def test_insert_papers_keeps_url(conn):
    insert_papers(conn, [{"doi": "arxiv:1", "title": "T", "abstract": "", "venue": "arXiv", "year": 2026,
                          "citation_count": 0, "url": "https://arxiv.org/abs/1", "published": "2026-12-08"}])
    row = conn.execute("SELECT url, published FROM papers WHERE doi='arxiv:1'").fetchone()
    assert row == ("https://arxiv.org/abs/1", "2026-12-08")


def test_news_roundtrip_and_ignore_duplicates(conn):
    item = {"url": "https://n/1", "title": "News One", "summary": "s", "source": "DCD", "published": "2026-12-08"}
    insert_news(conn, [item])
    insert_news(conn, [item])
    assert get_known_urls(conn) == {"https://n/1"}
    assert count_news(conn) == 1


def test_get_known_titles_spans_both_tables(conn):
    insert_papers(conn, [{"doi": "d1", "title": "Paper: One", "abstract": "", "venue": "TPEL", "year": 2026, "citation_count": 0}])
    insert_news(conn, [{"url": "https://n/1", "title": "News One!", "summary": "", "source": "x", "published": ""}])
    assert get_known_titles(conn) == {"paperone", "newsone"}
