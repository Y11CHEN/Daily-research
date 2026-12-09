import sqlite3
from datetime import date
from unittest.mock import patch

import pytest

import config
from main import run_daily, run_init

PAPER = {"doi": "10.1109/TPEL.2026.1", "title": "DAB for Supercapacitor", "abstract": "We propose a DAB.",
         "venue": "TPEL", "year": 2026, "citation_count": 0, "url": "https://doi.org/10.1109/TPEL.2026.1",
         "published": ""}
ARXIV_DUP = {**PAPER, "doi": "arxiv:2612.1", "title": "DAB for supercapacitor", "venue": "arXiv",
             "url": "https://arxiv.org/abs/2612.1", "published": "2026-12-08"}
NEWS = {"url": "https://n/1", "title": "NVIDIA 800 VDC", "summary": "800 VDC rack.", "source": "DCD",
        "published": "2026-12-08"}
TUESDAY = date(2026, 12, 8)
MONDAY = date(2026, 12, 7)


def _fake_rank(items, profile, key, model):
    return [{**i, "score": 8, "summary_zh": "摘要", "relevance_zh": "关系"} for i in items]


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "papers.db"))
    monkeypatch.setattr(config, "DIGEST_DIR", str(tmp_path / "digests"))
    monkeypatch.setattr(config, "RECIPIENT_EMAILS", ["reader@example.com"])
    with patch("main.fetch_papers_ieee", return_value=[PAPER]), \
         patch("main.enrich_with_semantic_scholar", side_effect=lambda ps: ps) as enrich, \
         patch("main.fetch_papers_arxiv", return_value=[ARXIV_DUP]), \
         patch("main.fetch_news", return_value=[NEWS]), \
         patch("main.rank_items", side_effect=_fake_rank) as rank, \
         patch("main.analyze_trends", return_value="趋势") as trends, \
         patch("main.send_email") as send:
        yield {"tmp": tmp_path, "rank": rank, "trends": trends, "send": send, "enrich": enrich}


def test_run_daily_sends_email_and_writes_digest(env):
    path = run_daily(today=TUESDAY)
    assert path == env["tmp"] / "digests" / "2026" / "12" / "2026-12-08.md"
    md = path.read_text(encoding="utf-8")
    assert "DAB for Supercapacitor" in md
    assert "NVIDIA 800 VDC" in md
    subject = env["send"].call_args.kwargs["subject"]
    assert subject == "[Research Daily] 2026-12-08 | 论文 1 · 新闻 1"
    assert env["send"].call_args.kwargs["recipients"] == ["reader@example.com"]


def test_run_daily_dedupes_arxiv_copy_of_ieee_paper(env):
    run_daily(today=TUESDAY)
    items = env["rank"].call_args.args[0]
    assert [i["id"] for i in items if i["kind"] == "paper"] == ["p1"]
    assert items[0]["title"] == "DAB for Supercapacitor"


def test_run_daily_stores_items_so_next_run_skips_them(env):
    run_daily(today=TUESDAY)
    run_daily(today=TUESDAY)
    assert env["rank"].call_count == 1
    subject = env["send"].call_args.kwargs["subject"]
    assert subject == "[Research Daily] 2026-12-08 | 论文 0 · 新闻 0"


def test_run_daily_trends_only_on_monday(env):
    run_daily(today=TUESDAY)
    env["trends"].assert_not_called()


def test_run_daily_trends_on_monday(env):
    md = run_daily(today=MONDAY).read_text(encoding="utf-8")
    env["trends"].assert_called_once()
    assert "本周趋势分析" in md


def test_dry_run_does_not_send_or_touch_db(env):
    path = run_daily(dry_run=True, today=TUESDAY)
    env["send"].assert_not_called()
    assert path == env["tmp"] / "digests" / "_dryrun" / "2026-12-08.md"
    assert (env["tmp"] / "digests" / "_dryrun" / "2026-12-08.html").exists()
    assert not (env["tmp"] / "papers.db").exists()


def test_dry_run_leaves_existing_db_unchanged(env):
    with sqlite3.connect(config.DB_PATH) as conn:
        conn.execute("CREATE TABLE marker (x INTEGER)")
    run_daily(dry_run=True, today=TUESDAY)
    with sqlite3.connect(config.DB_PATH) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert tables == {"marker"}


def test_only_new_ieee_papers_are_enriched(env):
    run_daily(today=TUESDAY)
    enriched = env["enrich"].call_args.args[0]
    assert [p["doi"] for p in enriched] == ["10.1109/TPEL.2026.1"]


def test_error_adds_warning_to_subject(env):
    with patch("main.fetch_news", side_effect=Exception("rss down")):
        run_daily(today=TUESDAY)
    assert env["send"].call_args.kwargs["subject"].startswith("⚠️ [Research Daily]")


@patch("main.insert_papers")
@patch("main.enrich_with_semantic_scholar", return_value=[])
@patch("main.fetch_papers_ieee", return_value=[])
def test_run_init_does_not_send_email(mock_fetch, mock_enrich, mock_insert, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "papers.db"))
    with patch("main.send_email") as mock_send:
        run_init()
        mock_send.assert_not_called()


def test_today_kst_is_utc_plus_9():
    from datetime import datetime, timedelta, timezone
    from main import today_kst
    expected = (datetime.now(timezone.utc) + timedelta(hours=9)).date()
    assert today_kst() == expected


def test_run_daily_without_explicit_date(env):
    path = run_daily()
    assert path.exists()


def test_error_banner_never_contains_api_key(env):
    import logging
    def leaky(*a, **k):
        logging.getLogger("fetcher").error("boom url https://x?apikey=SECRET999&q=1")
        return []
    with patch("main.fetch_papers_ieee", side_effect=leaky):
        md = run_daily(today=TUESDAY).read_text(encoding="utf-8")
    html = env["send"].call_args.kwargs["html"]
    assert "SECRET999" not in md and "SECRET999" not in html
    assert "apikey=***" in md


def test_missing_recipients_fails_before_touching_db(env, monkeypatch):
    monkeypatch.setattr(config, "RECIPIENT_EMAILS", [])
    with pytest.raises(RuntimeError):
        run_daily(today=TUESDAY)
    assert not (env["tmp"] / "papers.db").exists()


def test_missing_recipients_ok_for_dry_run(env, monkeypatch):
    monkeypatch.setattr(config, "RECIPIENT_EMAILS", [])
    assert run_daily(dry_run=True, today=TUESDAY).exists()


def test_overflow_is_not_stored_and_ranked_next_run(env, monkeypatch):
    monkeypatch.setattr(config, "MAX_PAPER_CANDIDATES", 1)
    second = {**PAPER, "doi": "10.1109/TPEL.2026.2", "title": "Three-Port Converter",
              "url": "https://doi.org/10.1109/TPEL.2026.2"}
    with patch("main.fetch_papers_ieee", return_value=[PAPER, second]), \
         patch("main.fetch_papers_arxiv", return_value=[]):
        run_daily(today=TUESDAY)
        first_titles = [i["title"] for i in env["rank"].call_args.args[0] if i["kind"] == "paper"]
        run_daily(today=TUESDAY)
        second_titles = [i["title"] for i in env["rank"].call_args.args[0] if i["kind"] == "paper"]
    assert first_titles == ["DAB for Supercapacitor"]
    assert second_titles == ["Three-Port Converter"]


def test_arxiv_is_not_starved_by_ieee_backlog(env, monkeypatch):
    monkeypatch.setattr(config, "MAX_PAPER_CANDIDATES", 2)
    ieee = [{**PAPER, "doi": f"10.1109/x.{n}", "title": f"IEEE paper {n}", "url": f"https://doi.org/x{n}"}
            for n in range(5)]
    arx = {**ARXIV_DUP, "title": "Fresh arXiv preprint"}
    with patch("main.fetch_papers_ieee", return_value=ieee), patch("main.fetch_papers_arxiv", return_value=[arx]):
        run_daily(today=TUESDAY)
    titles = [i["title"] for i in env["rank"].call_args.args[0] if i["kind"] == "paper"]
    assert "Fresh arXiv preprint" in titles
