import argparse
import logging
import shutil
import sqlite3
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import config
from analyzer import analyze_trends, rank_items
from db import (count_news, get_known_dois, get_known_titles, get_known_urls, get_recent_papers,
                init_db, insert_news, insert_papers, normalize_title)
from fetcher import enrich_with_semantic_scholar, fetch_papers_arxiv, fetch_papers_ieee, redact
from news import fetch_news
from reporter import build_email_html, build_markdown, send_email
from selector import dedupe, select_items

Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.FileHandler("logs/run.log", encoding="utf-8"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class _ErrorCollector(logging.Handler):
    """Captures ERROR-level log records so the email can surface failures."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        msg = redact(record.getMessage())
        if msg not in self.messages:
            self.messages.append(msg)


KST = timezone(timedelta(hours=9))  # Korea has no DST; avoids needing tzdata on Windows


def today_kst() -> date:
    return datetime.now(KST).date()


def _date_range(days_back: int) -> tuple[str, str]:
    end = datetime.today()
    start = end - timedelta(days=days_back)
    return start.strftime("%Y%m%d"), end.strftime("%Y%m%d")


def _safe(name: str, fn, *args, **kwargs) -> list:
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        logger.error("%s failed: %s", name, e)
        return []


def _to_items(papers: list[dict], news: list[dict]) -> list[dict]:
    items = []
    for n, p in enumerate(papers, 1):
        items.append({"id": f"p{n}", "kind": "paper", "title": p["title"], "text": p.get("abstract", ""),
                      "source": p["venue"], "url": p.get("url", ""), "date": p.get("published", "")})
    for n, a in enumerate(news, 1):
        items.append({"id": f"n{n}", "kind": "news", "title": a["title"], "text": a.get("summary", ""),
                      "source": a["source"], "url": a["url"], "date": a.get("published", "")})
    return items


def run_init() -> None:
    logger.info("Seeding %d years of historical data — no email will be sent", config.HISTORY_YEARS)
    start_date, end_date = _date_range(config.HISTORY_YEARS * 365)
    papers = fetch_papers_ieee(start_date, end_date, config.IEEE_XPLORE_API_KEY)
    papers = enrich_with_semantic_scholar(papers)
    with sqlite3.connect(config.DB_PATH) as conn:
        init_db(conn)
        known = get_known_dois(conn)
        new = [p for p in papers if p["doi"] not in known]
        insert_papers(conn, new)
    logger.info("Init complete — stored %d papers", len(new))


def run_daily(dry_run: bool = False, today: date | None = None) -> Path:
    if not dry_run and not config.RECIPIENT_EMAILS:
        # Fail before touching the DB, otherwise items would be marked seen but never emailed.
        raise RuntimeError("RECIPIENT_EMAILS is empty — set it as an environment variable / GitHub secret")
    today = today or today_kst()
    date_label = today.isoformat()
    is_monday = today.weekday() == 0
    errors = _ErrorCollector()
    logging.getLogger().addHandler(errors)

    try:
        db_path = config.DB_PATH
        tmp_dir = None
        if dry_run:
            tmp_dir = tempfile.mkdtemp()
            db_path = str(Path(tmp_dir) / "papers.db")
            if Path(config.DB_PATH).exists():
                shutil.copy(config.DB_PATH, db_path)

        start_date, end_date = _date_range(config.LOOKBACK_DAYS)
        ieee = _safe("IEEE fetch", fetch_papers_ieee, start_date, end_date, config.IEEE_XPLORE_API_KEY)
        arxiv = _safe("arXiv fetch", fetch_papers_arxiv, config.QUERY_GROUPS, config.ARXIV_LOOKBACK_DAYS, today=today)
        news = _safe("News fetch", fetch_news, config.NEWS_QUERIES, config.NEWS_FEEDS, config.NEWS_KEYWORDS,
                     config.NEWS_LOOKBACK_DAYS, today=today)

        with sqlite3.connect(db_path) as conn:
            init_db(conn)
            known_titles = get_known_titles(conn)
            # IEEE first in dedupe so the published version wins over an arXiv copy.
            new_papers = dedupe(ieee + arxiv, "doi", get_known_dois(conn), known_titles)
            new_news = dedupe(news, "url", get_known_urls(conn),
                              known_titles | {normalize_title(p["title"]) for p in new_papers})

            # arXiv / news have short lookback windows, so they go first; IEEE overflow is
            # retried tomorrow (30-day window). Only items that are actually ranked are stored,
            # so nothing is marked "seen" without having been shown.
            ordered = [p for p in new_papers if p["venue"] == "arXiv"] + [p for p in new_papers if p["venue"] != "arXiv"]
            cand_papers = ordered[:config.MAX_PAPER_CANDIDATES]
            cand_news = new_news[:config.MAX_NEWS_CANDIDATES]
            overflow = len(new_papers) - len(cand_papers) + len(new_news) - len(cand_news)
            if overflow:
                logger.info("%d items over the candidate limit, deferred to a later run", overflow)

            cand_ieee = [p for p in cand_papers if p["venue"] != "arXiv"]
            if cand_ieee:
                enriched = _safe("Semantic Scholar", enrich_with_semantic_scholar, cand_ieee) or cand_ieee
                by_doi = {p["doi"]: p for p in enriched}
                cand_papers = [by_doi.get(p["doi"], p) for p in cand_papers]
            insert_papers(conn, cand_papers)
            insert_news(conn, cand_news)
            new_papers = cand_papers

            items = _to_items(cand_papers, cand_news)
            ranked = rank_items(items, config.RESEARCH_PROFILE, config.GEMINI_API_KEY, config.GEMINI_MODEL) if items else []
            selection = select_items(ranked, **config.SELECTION)

            trend_text = None
            if is_monday:
                historical = get_recent_papers(conn, years=config.HISTORY_YEARS)
                trend_text = analyze_trends(new_papers, historical, config.GEMINI_API_KEY, config.GEMINI_MODEL)

            stats = {"papers": conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0], "news": count_news(conn)}

        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        md = build_markdown(selection, date_label, trend_text, errors.messages)
        html = build_email_html(selection, date_label, trend_text, errors.messages, stats)

        if dry_run:
            out_dir = Path(config.DIGEST_DIR) / "_dryrun"
        else:
            out_dir = Path(config.DIGEST_DIR) / f"{today.year}" / f"{today.month:02d}"
        out_dir.mkdir(parents=True, exist_ok=True)
        md_path = out_dir / f"{date_label}.md"
        md_path.write_text(md, encoding="utf-8")

        if dry_run:
            (out_dir / f"{date_label}.html").write_text(html, encoding="utf-8")
            logger.info("Dry run complete — %s", md_path)
            return md_path

        shown = selection["must_read"] + selection["papers"] + selection["news"] + selection["unscored"]
        n_papers = sum(1 for i in shown if i["kind"] == "paper")
        n_news = sum(1 for i in shown if i["kind"] == "news")
        warn = "⚠️ " if errors.messages else ""
        subject = f"{warn}[Research Daily] {date_label} | 论文 {n_papers} · 新闻 {n_news}"
        send_email(html=html, subject=subject, smtp_host=config.SMTP_HOST, smtp_port=config.SMTP_PORT,
                   sender=config.SENDER_EMAIL, password=config.SENDER_PASSWORD,
                   recipients=config.RECIPIENT_EMAILS)
        logger.info("Digest sent — %d papers, %d news", n_papers, n_news)
        return md_path
    finally:
        logging.getLogger().removeHandler(errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Research Daily digest")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--init", action="store_true", help="Seed 2 years of IEEE history (no email)")
    group.add_argument("--dry-run", action="store_true", help="Fetch and rank, write digests/_dryrun, no email, DB untouched")
    args = parser.parse_args()
    if args.init:
        run_init()
    else:
        run_daily(dry_run=args.dry_run)
