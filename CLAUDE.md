# CLAUDE.md — Research Daily

A daily automated pipeline that fetches papers from IEEE Xplore and arXiv along with industrial news from Google News / RSS feeds, enriches IEEE papers with Semantic Scholar citation counts, scores and summarizes candidates in Chinese using Google Gemini, selects top items, archives Markdown to `digests/`, and emails an HTML digest (with a weekly trend analysis on Mondays).

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in real keys
```

Required `.env` / GitHub Secrets keys: `GEMINI_API_KEY`, `IEEE_XPLORE_API_KEY`, `SENDER_EMAIL`, `SENDER_PASSWORD`, `RECIPIENT_EMAILS` (comma-separated, e.g. `you@example.com`; never hardcode real email addresses in code or docs).  
Optional overrides: `GEMINI_MODEL` (default `gemini-2.5-pro`), `SMTP_HOST`, `SMTP_PORT`, `LOOKBACK_DAYS` (`30`), `ARXIV_LOOKBACK_DAYS` (`3`), `NEWS_LOOKBACK_DAYS` (`2`), `HISTORY_YEARS` (`2`), `DB_PATH` (`papers.db`), `DIGEST_DIR` (`digests`).

## Run

```bash
# First-time only: seed 2 years of historical IEEE papers (no email sent)
python main.py --init

# Daily digest (fetch → dedupe → enrich → rank → select → archive & email)
python main.py

# Dry run (writes digests/_dryrun/YYYY-MM-DD.{md,html}, no email, papers.db untouched)
python main.py --dry-run
```

Scheduled via GitHub Actions in `.github/workflows/daily.yml` at `30 21 * * *` UTC (06:30 KST) and via manual `workflow_dispatch`. The workflow initializes `papers.db` on first run and commits updated `papers.db` and `digests/` back to the repository.

## Tests

```bash
python -m pytest tests/ -v            # all tests
python -m pytest tests/test_db.py -v  # single module
```

Tests mock all external HTTP and Gemini calls — no real network requests are made during tests.

## Architecture

Data flows left-to-right across modules:

```
fetcher.py + news.py  →  db.py + selector.py  →  analyzer.py  →  selector.py  →  reporter.py
```

| Module | Role |
|---|---|
| `config.py` | Loads env vars (`parse_emails`, `GEMINI_MODEL`, `RECIPIENT_EMAILS`, `USER_AGENT`, lookback windows, paths) and USER SETTINGS (`QUERY_GROUPS`, `VENUES`, `NEWS_QUERIES`, `NEWS_FEEDS`, `NEWS_KEYWORDS`, `RESEARCH_PROFILE`, `SELECTION`, candidate caps) |
| `fetcher.py` | `group_query()` and `fetch_papers_ieee()` paginate IEEE Xplore (`QUERY_GROUPS` × `VENUES`); `enrich_with_semantic_scholar()` adds citation counts; `arxiv_query()` and `fetch_papers_arxiv()` query the arXiv API |
| `news.py` | `google_news_url()` and `fetch_news()` fetch Google News RSS queries and fixed `NEWS_FEEDS`, applying lookback cutoff and `NEWS_KEYWORDS` pre-filtering |
| `db.py` | SQLite helpers — `normalize_title`, `init_db`, `insert_papers`, `get_known_dois`, `get_recent_papers`, `insert_news`, `get_known_urls`, `get_known_titles`, `count_news` |
| `selector.py` | `dedupe()` filters known/duplicate items by primary key (DOI/URL) and normalized title; `select_items()` partitions ranked items into `must_read` (top 3 with score ≥ 7, excluded from lower sections), `papers` (up to 8 with score ≥ 6), `news` (up to 5 with score ≥ 6), `unscored`, and `rest` |
| `analyzer.py` | `rank_items()` sends up to 40 papers + 20 news items to Gemini for JSON scoring (`id`, `score`, `summary_zh`, `relevance_zh`); `analyze_trends()` generates the Monday Chinese trend analysis |
| `reporter.py` | `build_markdown()` renders `digests/YYYY/MM/YYYY-MM-DD.md`; `build_email_html()` renders the HTML digest; `send_email()` sends via SMTP |
| `main.py` | Orchestrates `run_init()` and `run_daily()` (using `_ErrorCollector` to surface failures in the digest and email subject) |

### Key invariants

- **Primary keys & dedupe:** Papers use `doi` (`arxiv:<id>` for arXiv) and news items use `url` as SQLite primary keys; `dedupe()` also deduplicates across sources via `normalize_title()`.
- **Source-of-truth metadata:** Gemini only returns `id`, `score`, `summary_zh`, and `relevance_zh`. Titles, URLs, and sources always come directly from the upstream data sources.
- **Email & archives:** Email subject is `[Research Daily] YYYY-MM-DD | 论文 N · 新闻 M` (prefixed with `⚠️ ` on errors). Production archives go to `digests/YYYY/MM/YYYY-MM-DD.md`; `--dry-run` writes to `digests/_dryrun/` (git-ignored).
- **Outgoing User-Agent:** All outgoing HTTP requests use `config.USER_AGENT` (`research-daily/1.0`) with no personal info.
- **Customization:** Edit `config.py` USER SETTINGS only (`QUERY_GROUPS`, `VENUES`, `NEWS_QUERIES`, `NEWS_FEEDS`, `NEWS_KEYWORDS`, `RESEARCH_PROFILE`, `SELECTION`) — no other module needs to change.

## Gemini API usage

Both `rank_items()` and `analyze_trends()` in `analyzer.py` call Google Gemini via `google-genai` through `_generate()`, using the model specified by `config.GEMINI_MODEL` (env var `GEMINI_MODEL`, default `gemini-2.5-pro`). `_generate()` retries once after 30 seconds on failure; if `rank_items()` still fails, affected items fall back to `score=None` (rendered under `未评分`).
