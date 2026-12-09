# Research Daily

[English](README.md) | [한국어](README_ko.md)

一个每日科研速递模板仓库。它每天早上自动抓取 IEEE Xplore 和 arXiv 最新论文以及行业新闻（Google News + RSS），由 Gemini 对照你的研究档案给每条内容打 0–10 分，并生成 2–3 句中文摘要与一句课题相关性说明，随后发送 HTML 邮件摘要并在 `digests/` 目录归档 Markdown。每周一还会额外附带基于近期文献的趋势分析。

## 输出示例

以下是使用 `config.py` 默认示例课题（SiC / GaN 宽禁带功率变换器）生成的简短 Markdown 示例：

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

## 快速上手

1. **基于模板创建仓库**
   点击 **Use this template → Create a new repository**。强烈建议选择 **Private（私有仓库）**：工作流每天都会向仓库提交 `digests/` 和 `papers.db`，其中会暴露你的研究方向并包含论文摘要。

2. **编辑 `config.py` 中的 `USER SETTINGS` 区域**
   将默认的 SiC / GaN 示例课题替换为你的方向：
   - `QUERY_GROUPS`：IEEE Xplore 和 arXiv 的查询组，每组查询条件为 `(topic 任一) AND (context 任一)`。
   - `VENUES`：监控的 IEEE 期刊与会议（缩写 → 精确的 IEEE 出版物全称）。
   - `NEWS_QUERIES`：Google News 搜索关键词列表。
   - `NEWS_FEEDS`：固定 RSS 源（来源名称 → Feed 地址）。
   - `NEWS_KEYWORDS`：新闻标题或摘要的粗筛关键词（必须全部使用**小写**）。
   - `RESEARCH_PROFILE`：Gemini 给每条内容打分所依据的研究档案。

   写好 `RESEARCH_PROFILE` 的 4 条建议（写得越具体，打分越准确）：
   - 明确写出你的研究方向。
   - 简要说明你已经做过或完成了什么。
   - 列出当前最想回答的 2–4 个具体问题。
   - 指明应该优先关注的内容和应当降权的内容。

3. **获取 API 密钥与发信密码**
   - **Gemini API 密钥**：[aistudio.google.com/apikey](https://aistudio.google.com/apikey)
   - **IEEE Xplore API 密钥**：[developer.ieee.org](https://developer.ieee.org/)
   - **Gmail 应用专用密码**：[myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)（需先开启两步验证；将其填作 `SENDER_PASSWORD`，**不要**使用 Gmail 登录密码）

4. **配置 5 个仓库 Secrets**
   打开仓库的 **Settings → Secrets and variables → Actions**，添加以下 5 项：
   - `GEMINI_API_KEY`
   - `IEEE_XPLORE_API_KEY`
   - `SENDER_EMAIL`（例如 `you@example.com`）
   - `SENDER_PASSWORD`（Gmail 应用专用密码）
   - `RECIPIENT_EMAILS`（收件人邮箱，多个用英文逗号分隔，例如 `you@example.com` 或 `a@example.com, b@example.com`）

   在 5 个 Secrets 全部配置完成前，工作流会自动静默跳过，不会每天报错。

5. **首次运行**
   进入 **Actions** 标签页 → 选择 **Research Daily** → 点击 **Run workflow**。首次运行会自动执行 `--init` 建立过去两年的 IEEE 文献基线（耗时数分钟，基线初始化不发邮件），随后运行每日推送并发送第一封速递邮件。

## 定时计划

`.github/workflows/daily.yml` 的默认定时为 `cron: '30 21 * * *'`（**UTC 21:30 = 韩国时间 KST 06:30**）。

GitHub Actions 的 cron 时间始终使用 **UTC**。如需改到其他时区，将目标本地时间换算为 UTC 并修改 `.github/workflows/daily.yml` 中的 `cron` 即可（例如北京时间 UTC+8 的 07:00 对应 `'0 23 * * *'`；UTC-5 的 07:00 对应 `'0 12 * * *'`）。GitHub 定时任务在高峰期可能会延迟最多约 30 分钟。

## 本地运行

```bash
pip install -r requirements.txt
cp .env.example .env                # 填写 5 项必填密钥和邮箱
python main.py --dry-run            # 输出到 digests/_dryrun/，不发邮件，不改动真实 papers.db
python main.py --init               # 建立过去两年的 IEEE 历史基线（不发邮件）
python main.py                      # 运行每日速递并发送邮件
python -m pytest tests/ -q          # 运行单元测试（所有外部网络与 Gemini 调用均已 mock）
```

## 进阶自定义

- **输出语言与评分标准**：修改 `analyzer.py` 中的 `_RANK_PROMPT` 和 `_TREND_PROMPT` 提示词。
- **各栏目条数与分数线**：修改 `config.py` 中的 `SELECTION`（默认：今日必看前 3 条且 ≥ 7 分，论文最多 8 篇且 ≥ 6 分，工业新闻最多 5 条且 ≥ 6 分）。
- **切换 Gemini 模型**：通过环境变量 `GEMINI_MODEL` 指定（默认 `gemini-2.5-pro`）。

## 工作原理

| 模块 | 职责 |
|---|---|
| `fetcher.py` | 按 `QUERY_GROUPS` × `VENUES` 抓取 IEEE Xplore 与 arXiv 论文，并用 Semantic Scholar 补充 IEEE 论文引用数 |
| `news.py` | 抓取 Google News RSS 搜索结果和固定 `NEWS_FEEDS`，应用回看窗口与 `NEWS_KEYWORDS` 粗筛 |
| `db.py` | 管理 SQLite 数据库（`papers.db`），存取论文、新闻、已知 DOI/URL/标题及两年历史记录 |
| `selector.py` | 按 DOI/URL 和归一化标题去重，并按分数划分为今日必看、论文、工业新闻、未评分与其余候选 |
| `analyzer.py` | 调用 Gemini 对候选条目打 0–10 分并生成中文摘要与相关性说明，周一额外生成趋势分析 |
| `reporter.py` | 生成 Markdown 归档（`digests/YYYY/MM/YYYY-MM-DD.md`）与 HTML 邮件并通过 SMTP 发送 |
| `main.py` | 编排 `--init`、`--dry-run` 与每日流程，收集错误信息并汇总到速递正文和邮件标题中 |

## 隐私与安全

- API 密钥和收件人邮箱仅保存在 GitHub Secrets（或已被 git 忽略的本地 `.env`）中。
- 错误信息在写入日志或展示在速递提示栏前会自动脱敏隐藏 API 密钥。
- 日志仅记录收件人数量，不记录具体收件人邮箱地址。
- 切勿将真实邮箱地址写入 `config.py` 或任何受 Git 跟踪的文件中。

## 许可证

MIT，详见 [LICENSE](LICENSE)。
