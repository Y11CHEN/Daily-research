import os
from dotenv import load_dotenv

load_dotenv()

# =====================================================================
# USER SETTINGS — edit this section to customise the digest
# =====================================================================

# 👉 下面整段 USER SETTINGS 是一个示例课题（SiC / GaN 宽禁带功率变换器）。
#    换成你自己的方向：改 QUERY_GROUPS、NEWS_*、RESEARCH_PROFILE 即可，其他模块不用动。

# IEEE / arXiv 查询组：每组查询 = (topic 任一) AND (context 任一)
QUERY_GROUPS: list[dict] = [
    {   # ① 器件：宽禁带功率器件在变换器里的应用
        "name": "devices",
        "topic": ["SiC", "GaN", "silicon carbide", "gallium nitride", "wide bandgap", "wide-bandgap"],
        "context": [
            "converter", "inverter", "gate driver", "switching loss",
            "short-circuit", "thermal", "reliability",
        ],
    },
    {   # ② 应用：EV 充电与固态变压器
        "name": "applications",
        "topic": ["on-board charger", "EV charger", "fast charging", "solid-state transformer"],
        "context": ["SiC", "GaN", "bidirectional", "DC-DC", "efficiency", "power density"],
    },
]

# IEEE venues to monitor (abbreviation → exact IEEE publication title)
VENUES: dict[str, str] = {
    "TPEL": "IEEE Transactions on Power Electronics",
    "TIE": "IEEE Transactions on Industrial Electronics",
    "ECCE": "IEEE Energy Conversion Congress and Exposition",
    "APEC": "IEEE Applied Power Electronics Conference and Exposition",
    "JESTPE": "IEEE Journal of Emerging and Selected Topics in Power Electronics",
    "OJPEL": "IEEE Open Journal of Power Electronics",
    "TIA": "IEEE Transactions on Industry Applications",
    "TSG": "IEEE Transactions on Smart Grid",
}

# 工业新闻：Google News 搜索词 + 固定 RSS
NEWS_QUERIES: list[str] = [
    "GaN power converter",
    "SiC MOSFET EV charger",
    '"solid-state transformer"',
    "wide bandgap power semiconductor",
]
NEWS_FEEDS: dict[str, str] = {
    "Power Electronics News": "https://www.powerelectronicsnews.com/feed/",
    "Semiconductor Today": "https://www.semiconductor-today.com/rss/news.xml",
}
# 新闻粗筛：标题或摘要里至少出现一个（全小写）
NEWS_KEYWORDS: list[str] = [
    "sic", "gan", "silicon carbide", "gallium nitride", "wide bandgap", "wide-bandgap",
    "power semiconductor", "mosfet", "inverter", "converter", "charger", "solid-state transformer",
]

# 研究档案：Gemini 按它给每条打分。写得越具体，打分越准。
# 建议写清楚：研究方向、已经做了什么、现在想回答的几个问题、优先和降低的内容。
RESEARCH_PROFILE: str = """
研究方向：SiC / GaN 宽禁带器件在高功率密度变换器中的应用。
当前关注三个问题：
- Q1 器件与驱动：SiC MOSFET / GaN HEMT 的栅极驱动、短路保护、开关损耗建模
- Q2 应用拓扑：车载充电机（OBC）和直流快充里的双向 DC-DC，追求效率和功率密度
- Q3 可靠性：结温估计、热管理、寿命预测
优先：直接服务 Q1–Q3 的论文；主要器件厂商（Infineon、Wolfspeed、onsemi、Navitas、EPC、ROHM 等）的新产品和量产动态。
降低：只涉及 Si IGBT 的论文；纯半导体工艺、材料生长类论文；股价、财报类新闻。
"""

# 选条目规则
SELECTION: dict = {
    "must_read_n": 3, "must_read_min": 7,
    "paper_min": 6, "paper_max": 8,
    "news_min": 6, "news_max": 5,
}
MAX_PAPER_CANDIDATES: int = 40
MAX_NEWS_CANDIDATES: int = 20

# =====================================================================
# SYSTEM SETTINGS — no need to change these normally
# =====================================================================


def parse_emails(raw: str) -> list[str]:
    return [e.strip() for e in raw.split(",") if e.strip()]


GEMINI_API_KEY: str = os.environ["GEMINI_API_KEY"]
IEEE_XPLORE_API_KEY: str = os.environ["IEEE_XPLORE_API_KEY"]
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-pro")

RECIPIENT_EMAILS: list[str] = parse_emails(os.getenv("RECIPIENT_EMAILS", ""))
SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
SENDER_EMAIL: str = os.environ["SENDER_EMAIL"]
SENDER_PASSWORD: str = os.environ["SENDER_PASSWORD"]

LOOKBACK_DAYS: int = int(os.getenv("LOOKBACK_DAYS", "30"))
ARXIV_LOOKBACK_DAYS: int = int(os.getenv("ARXIV_LOOKBACK_DAYS", "3"))
NEWS_LOOKBACK_DAYS: int = int(os.getenv("NEWS_LOOKBACK_DAYS", "2"))
HISTORY_YEARS: int = int(os.getenv("HISTORY_YEARS", "2"))
DB_PATH: str = os.getenv("DB_PATH", "papers.db")
DIGEST_DIR: str = os.getenv("DIGEST_DIR", "digests")
IEEE_API_BASE: str = "https://ieeexploreapi.ieee.org/api/v1/search/articles"
USER_AGENT: str = "research-daily/1.0"
