import re
import sqlite3
from datetime import datetime


def normalize_title(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.lower())


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS papers (
            doi TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            abstract TEXT,
            venue TEXT,
            year INTEGER,
            citation_count INTEGER DEFAULT 0,
            fetched_at TEXT DEFAULT (datetime('now')),
            url TEXT DEFAULT '',
            published TEXT DEFAULT ''
        )
    """)
    existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(papers)").fetchall()}
    if "url" not in existing_cols:
        conn.execute("ALTER TABLE papers ADD COLUMN url TEXT DEFAULT ''")
    if "published" not in existing_cols:
        conn.execute("ALTER TABLE papers ADD COLUMN published TEXT DEFAULT ''")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_papers_year ON papers(year)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS news (
            url TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            summary TEXT,
            source TEXT,
            published TEXT,
            fetched_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()


def insert_papers(conn: sqlite3.Connection, papers: list[dict]) -> None:
    rows = [
        {
            **p,
            "url": p.get("url") or "",
            "published": p.get("published") or "",
        }
        for p in papers
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO papers (doi, title, abstract, venue, year, citation_count, url, published)
           VALUES (:doi, :title, :abstract, :venue, :year, :citation_count, :url, :published)""",
        rows,
    )
    conn.commit()


def get_known_dois(conn: sqlite3.Connection) -> set[str]:
    cursor = conn.execute("SELECT doi FROM papers")
    return {row[0] for row in cursor.fetchall()}


def get_recent_papers(conn: sqlite3.Connection, years: int = 2) -> list[dict]:
    # cutoff_year is inclusive: years=2 in 2026 returns papers from 2024 onward
    cutoff_year = datetime.now().year - years
    cursor = conn.execute(
        "SELECT doi, title, abstract, venue, year, citation_count, fetched_at FROM papers WHERE year >= ?",
        (cutoff_year,),
    )
    cols = ["doi", "title", "abstract", "venue", "year", "citation_count", "fetched_at"]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def insert_news(conn: sqlite3.Connection, news: list[dict]) -> None:
    rows = [
        {
            "url": n["url"],
            "title": n["title"],
            "summary": n.get("summary", ""),
            "source": n.get("source", ""),
            "published": n.get("published", ""),
        }
        for n in news
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO news (url, title, summary, source, published)
           VALUES (:url, :title, :summary, :source, :published)""",
        rows,
    )
    conn.commit()


def get_known_urls(conn: sqlite3.Connection) -> set[str]:
    cursor = conn.execute("SELECT url FROM news")
    return {row[0] for row in cursor.fetchall()}


def get_known_titles(conn: sqlite3.Connection) -> set[str]:
    paper_titles = conn.execute("SELECT title FROM papers").fetchall()
    news_titles = conn.execute("SELECT title FROM news").fetchall()
    return {normalize_title(row[0]) for row in paper_titles + news_titles if row[0]}


def count_news(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) FROM news").fetchone()
    return row[0] if row else 0
