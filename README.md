# Research Daily

[中文](README_zh.md) | [한국어](README_ko.md)

A daily research digest template. Every morning it fetches new IEEE Xplore and arXiv papers plus industry news (Google News and RSS feeds), asks Gemini to score each item 0–10 against your research profile and write a 2–3 sentence Chinese summary plus one line on how it relates to your research, then emails you an HTML digest and archives Markdown in `digests/`. On Mondays it also adds a trend analysis across your recent papers.

## Sample Output

Below is a short Markdown example using the default example topic in `config.py` (SiC / GaN wide-bandgap power converters):

```markdown
# Research Daily · 2026-05-12

## 今日必看

### [Example Paper: Sub-Microsecond Short-Circuit Clamping for 1200 V SiC MOSFET Gate Drivers](https://example.com/paper-sic-sc)
TPEL · 2026-05-11 · 评分 9/10

提出一种带自偏置软关断回路的 1200 V SiC MOSFET 栅极驱动器，用于抑制桥臂直通短路过冲。实验在 600 V 测试母线下实现 0.8 μs 内关断，并将漏源峰值电压抑制在 820 V 以下。

🔗 和课题的关系：直接对应 Q1 栅极驱动与短路保护问题，可参考其软关断检测电路。

### [Example Paper: 22 kW Bidirectional GaN CLLC Converter for High-Density EV On-Board Chargers](https://example.com/paper-gan-obc)
APEC · 2026-05-10 · 评分 8/10

设计了一款基于 650 V GaN HEMT 的 22 kW 双向谐振车载充电机变换器，采用磁集成变压器减小体积。样机峰值效率达 97.6%，功率密度达到 5.8 kW/L。

🔗 和课题的关系：直接对应 Q2 车载充电机双向 DC-DC 效率与功率密度优化方向。

## 论文

### [Example Paper: Online Junction-Temperature Estimation for SiC Power Modules Using Switching Delay](https://example.com/paper-sic-thermal)
arXiv · 2026-05-11 · 评分 6/10

利用开通延迟时间作为温敏电参数，实现 SiC 功率模块在线结温估计并补偿负载电流影响。在不同工况下估计误差控制在 ±3.5 °C 以内，无需额外芯片内传感器。

🔗 和课题的关系：与 Q3 结温估计和热可靠性直接相关，但尚未覆盖长期老化漂移。

## 工业新闻

### [ExampleSemi Announces Automotive-Grade 650 V GaN Power Stage for Fast Chargers](https://example.com/news-gan-stage)
Power Electronics News · 2026-05-11 · 评分 6/10

ExampleSemi 发布面向车载与直流快充的 650 V 车规级 GaN 集成驱动功率级芯片，内置过流与过温保护。首批工程样片计划于第三季度提供给整车与充电桩厂商评估。

🔗 和课题的关系：涉及 Q1/Q2 关注的车规 GaN 器件量产动态，可跟踪其驱动集成方案。
```

## Quick Start

1. **Create your repository**
   Click **Use this template → Create a new repository**. Choose **Private** (strongly recommended): the workflow commits `digests/` and `papers.db` every day, which reveal your research topic and contain paper abstracts.

2. **Edit `USER SETTINGS` in `config.py`**
   Replace the example SiC / GaN topic with your own:
   - `QUERY_GROUPS`: each query group matches `(any topic term) AND (any context term)` on IEEE Xplore and arXiv.
   - `VENUES`: IEEE journals and conferences to monitor (`abbreviation -> exact IEEE publication title`).
   - `NEWS_QUERIES`: Google News search queries.
   - `NEWS_FEEDS`: fixed RSS feeds (`source name -> feed URL`).
   - `NEWS_KEYWORDS`: pre-filter keywords matched against titles and summaries (must be **lowercase**).
   - `RESEARCH_PROFILE`: the profile Gemini uses to score every item.

   Tips for a good `RESEARCH_PROFILE` (the more specific it is, the better the scores):
   - State your research direction clearly.
   - Describe what you have already done or built.
   - List the 2–4 concrete questions you are trying to answer.
   - Specify what to prioritise and what to rank down.

3. **Get API keys and an email password**
   - **Gemini API key**: [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
   - **IEEE Xplore API key**: [developer.ieee.org](https://developer.ieee.org/)
   - **Gmail App Password**: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) (requires 2-Step Verification; use this App Password as `SENDER_PASSWORD`, **not** your Gmail account password)

4. **Add 5 repository secrets**
   In your repository, open **Settings → Secrets and variables → Actions** and add:
   - `GEMINI_API_KEY`
   - `IEEE_XPLORE_API_KEY`
   - `SENDER_EMAIL` (e.g. `you@example.com`)
   - `SENDER_PASSWORD` (your Gmail App Password)
   - `RECIPIENT_EMAILS` (comma-separated, e.g. `you@example.com` or `a@example.com, b@example.com`)

   Until all 5 secrets exist, the workflow skips quietly instead of failing every day.

5. **Run the workflow**
   Open the **Actions** tab → **Research Daily** → **Run workflow**. On the first run, the workflow builds a 2-year IEEE baseline with `--init` (takes several minutes and sends no email for the baseline), then runs the daily digest and sends your first email.

## Schedule

`.github/workflows/daily.yml` runs on `cron: '30 21 * * *'` (**21:30 UTC = 06:30 KST**).

GitHub Actions cron schedules are always in **UTC**. To change the delivery time for another timezone, convert your target local time to UTC and update the `cron` line in `.github/workflows/daily.yml` (for example, 07:00 UTC+8 is `'0 23 * * *'`; 07:00 UTC-5 is `'0 12 * * *'`). GitHub may delay scheduled runs by up to ~30 minutes during busy periods.

## Run Locally

```bash
pip install -r requirements.txt
cp .env.example .env                # fill in the 5 required keys and emails
python main.py --dry-run            # writes digests/_dryrun/, no email, real papers.db untouched
python main.py --init               # seeds 2-year IEEE baseline (no email)
python main.py                      # runs daily digest and sends email
python -m pytest tests/ -q          # runs unit tests (all network/Gemini calls mocked)
```

## Customising Further

- **Output language & scoring rubric**: edit `_RANK_PROMPT` and `_TREND_PROMPT` in `analyzer.py`.
- **Section sizes & score cutoffs**: edit `SELECTION` in `config.py` (default: top 3 must-reads ≥ 7, up to 8 papers ≥ 6, up to 5 news items ≥ 6).
- **Gemini model**: set the `GEMINI_MODEL` environment variable (default `gemini-2.5-pro`).

## How It Works

| Module | Role |
|---|---|
| `fetcher.py` | Queries IEEE Xplore (`QUERY_GROUPS` × `VENUES`) and arXiv, and enriches IEEE papers with Semantic Scholar citation counts |
| `news.py` | Fetches Google News RSS queries and fixed `NEWS_FEEDS`, applying the lookback window and `NEWS_KEYWORDS` pre-filter |
| `db.py` | SQLite storage (`papers.db`) for papers, news items, known DOIs/URLs/titles, and 2-year history lookups |
| `selector.py` | Deduplicates items by DOI/URL and normalized title, then partitions ranked items into must-reads, papers, news, unscored, and rest |
| `analyzer.py` | Sends candidate items to Gemini for 0–10 scoring and Chinese summaries, and generates the Monday trend analysis |
| `reporter.py` | Renders Markdown archives (`digests/YYYY/MM/YYYY-MM-DD.md`), builds the HTML digest, and sends email via SMTP |
| `main.py` | Orchestrates `--init`, `--dry-run`, and daily runs, collecting errors to surface in the digest and email subject |

## Privacy Notes

- API keys and recipient email addresses live only in GitHub Secrets (or your git-ignored local `.env`).
- Error messages redact API keys before they are logged or displayed in digest alerts.
- Logs record only the recipient count, never recipient email addresses.
- Never put real email addresses in `config.py` or any other tracked file.

## License

MIT — see [LICENSE](LICENSE).
