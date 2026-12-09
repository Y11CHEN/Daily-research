# Research Daily

[English](README.md) | [中文](README_zh.md)

매일 아침 연구 다이제스트를 받아볼 수 있는 템플릿 저장소입니다. 매일 IEEE Xplore와 arXiv의 최신 논문 및 산업 뉴스(Google News + RSS)를 수집하고, Gemini가 개인 연구 프로필 기준으로 각 항목을 0–10점으로 채점해 2–3문장의 중국어 요약과 연구 관련성 한 줄을 작성한 뒤, HTML 이메일로 발송하고 `digests/`에 마크다운으로 아카이브합니다. 매주 월요일에는 최근 논문 기반의 트렌드 분석도 함께 추가됩니다.

## 출력 예시

`config.py`의 기본 예시 주제(SiC / GaN 와이드 밴드갭 전력변환기)로 생성된 짧은 마크다운 예시입니다:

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

## 빠른 시작

1. **템플릿으로 저장소 생성**
   **Use this template → Create a new repository**를 클릭합니다. **Private(비공개)** 선택을 강력히 권장합니다. 워크플로가 매일 `digests/`와 `papers.db`를 커밋하며, 여기에는 연구 주제와 논문 초록이 포함됩니다.

2. **`config.py`의 `USER SETTINGS` 블록 수정**
   기본 SiC / GaN 예시 주제를 본인 연구에 맞게 수정합니다:
   - `QUERY_GROUPS`: IEEE Xplore 및 arXiv 검색 그룹으로, 각 그룹은 `(topic 중 하나) AND (context 중 하나)` 조건으로 검색합니다.
   - `VENUES`: 모니터링할 IEEE 저널/학회 목록(`약어 -> 정확한 IEEE 출판물 제목`).
   - `NEWS_QUERIES`: Google News 검색어 목록.
   - `NEWS_FEEDS`: 고정 RSS 피드(`소스 이름 -> 피드 URL`).
   - `NEWS_KEYWORDS`: 뉴스 제목·요약 1차 필터링 키워드(모두 **소문자**로 작성).
   - `RESEARCH_PROFILE`: Gemini가 각 항목을 채점할 때 참고하는 연구 프로필.

   좋은 `RESEARCH_PROFILE` 작성 팁(구체적일수록 점수가 정확해집니다):
   - 연구 방향을 명확하게 적습니다.
   - 지금까지 수행하거나 구현한 내용을 간략히 설명합니다.
   - 현재 답을 찾고 있는 핵심 질문 2–4개를 적습니다.
   - 우선순위를 높일 항목과 점수를 낮출 항목을 명시합니다.

3. **API 키 및 이메일 비밀번호 발급**
   - **Gemini API 키**: [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
   - **IEEE Xplore API 키**: [developer.ieee.org](https://developer.ieee.org/)
   - **Gmail 앱 비밀번호**: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) (2단계 인증 필요; 일반 계정 비밀번호가 아니라 이 앱 비밀번호를 `SENDER_PASSWORD`로 사용)

4. **저장소 Secrets 5개 등록**
   저장소의 **Settings → Secrets and variables → Actions**에서 아래 5개를 추가합니다:
   - `GEMINI_API_KEY`
   - `IEEE_XPLORE_API_KEY`
   - `SENDER_EMAIL` (예: `you@example.com`)
   - `SENDER_PASSWORD` (Gmail 앱 비밀번호)
   - `RECIPIENT_EMAILS` (쉼표로 구분, 예: `you@example.com` 또는 `a@example.com, b@example.com`)

   5개가 모두 설정되기 전까지는 워크플로가 오류 없이 조용히 건너뜁니다.

5. **첫 실행**
   **Actions** 탭 → **Research Daily** → **Run workflow**를 클릭합니다. 첫 실행에서는 `--init`으로 최근 2년치 IEEE 기준 데이터를 구축한 뒤(몇 분 소요되며 기준 데이터에 대해서는 이메일을 보내지 않음), 일일 다이제스트를 실행해 첫 이메일을 발송합니다.

## 실행 스케줄

`.github/workflows/daily.yml`은 `cron: '30 21 * * *'`(**21:30 UTC = 06:30 KST**)에 실행됩니다.

GitHub Actions의 cron 스케줄은 항상 **UTC** 기준입니다. 다른 시간대로 변경하려면 원하는 현지 시각을 UTC로 변환해 `.github/workflows/daily.yml`의 `cron` 항목을 수정하세요(예: UTC+8 07:00 → `'0 23 * * *'`, UTC-5 07:00 → `'0 12 * * *'`). GitHub 예약 실행은 혼잡 시간대에 최대 약 30분까지 지연될 수 있습니다.

## 로컬 실행

```bash
pip install -r requirements.txt
cp .env.example .env                # 필수 키 및 이메일 5개 입력
python main.py --dry-run            # digests/_dryrun/에 저장, 이메일 미발송, 실제 papers.db 미변경
python main.py --init               # 최근 2년치 IEEE 기준 데이터 초기화 (이메일 미발송)
python main.py                      # 일일 다이제스트 실행 및 이메일 발송
python -m pytest tests/ -q          # 단위 테스트 실행 (모든 외부 네트워크·Gemini 호출 mock)
```

## 추가 커스터마이징

- **출력 언어 및 채점 기준**: `analyzer.py`의 `_RANK_PROMPT`와 `_TREND_PROMPT` 프롬프트를 수정합니다.
- **섹션별 개수 및 점수 기준**: `config.py`의 `SELECTION`을 수정합니다(기본값: 오늘의 필독 7점 이상 최대 3건, 논문 6점 이상 최대 8편, 산업 뉴스 6점 이상 최대 5건).
- **Gemini 모델 변경**: `GEMINI_MODEL` 환경 변수를 설정합니다(기본값 `gemini-2.5-pro`).

## 동작 방식

| 모듈 | 역할 |
|---|---|
| `fetcher.py` | `QUERY_GROUPS` × `VENUES` 기준으로 IEEE Xplore·arXiv 논문을 수집하고 Semantic Scholar 인용 수를 보강 |
| `news.py` | Google News RSS 검색과 고정 `NEWS_FEEDS`를 수집하고 기간 제한 및 `NEWS_KEYWORDS` 1차 필터 적용 |
| `db.py` | SQLite(`papers.db`)에 논문·뉴스, 기존 DOI/URL/제목 및 최근 2년 이력을 저장·조회 |
| `selector.py` | DOI/URL과 정규화된 제목으로 중복을 제거하고 점수에 따라 필독·논문·뉴스·미채점·기타로 분류 |
| `analyzer.py` | 후보 항목을 Gemini에 보내 0–10점 채점 및 중국어 요약을 생성하고, 월요일 트렌드 분석 작성 |
| `reporter.py` | 마크다운 아카이브(`digests/YYYY/MM/YYYY-MM-DD.md`)와 HTML 이메일을 생성하고 SMTP로 발송 |
| `main.py` | `--init`, `--dry-run`, 일일 실행을 총괄하며 오류를 수집해 다이제스트와 이메일 제목에 표시 |

## 개인정보 및 보안 안내

- API 키와 수신자 이메일 주소는 GitHub Secrets(또는 git에서 무시되는 로컬 `.env`)에만 저장됩니다.
- 오류 메시지는 로그에 기록되거나 다이제스트 경고에 표시되기 전에 API 키를 자동으로 마스킹합니다.
- 로그에는 수신자 수만 기록되며 수신자 이메일 주소는 남지 않습니다.
- `config.py`나 Git으로 추적되는 파일에는 실제 이메일 주소를 절대 넣지 마세요.

## 라이선스

MIT — [LICENSE](LICENSE) 참고.
