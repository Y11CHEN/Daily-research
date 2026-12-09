from unittest.mock import MagicMock, patch

from reporter import build_email_html, build_markdown, send_email


def _item(id_, kind, score, title=None, relevance="和 Q2 相关"):
    return {"id": id_, "kind": kind, "title": title or f"Title {id_}", "url": f"https://x/{id_}",
            "source": "TPEL" if kind == "paper" else "DCD", "date": "2026-12-08" if kind == "news" else "",
            "score": score, "summary_zh": f"摘要 {id_}", "relevance_zh": relevance}


EMPTY = {"must_read": [], "papers": [], "news": [], "unscored": [], "rest": []}
SEL = {
    "must_read": [_item("p1", "paper", 9)],
    "papers": [_item("p2", "paper", 6)],
    "news": [_item("n1", "news", 7)],
    "unscored": [],
    "rest": [_item("p3", "paper", 3)],
}
STATS = {"papers": 120, "news": 15}


def test_email_sections_and_fields():
    html = build_email_html(SEL, "2026-12-10", None, [], STATS)
    for text in ["Research Daily · 2026-12-10", "今日必看", "论文", "工业新闻",
                 "Title p1", "https://x/p1", "摘要 p1", "🔗 和课题的关系：和 Q2 相关",
                 "评分 9/10", "DCD · 2026-12-08", "库中共 120 篇论文、15 条新闻"]:
        assert text in html, text
    assert "Title p3" not in html
    assert "本周趋势分析" not in html


def test_email_escapes_html():
    sel = {**EMPTY, "papers": [_item("p1", "paper", 6, title="A <b>bold</b> & DAB")]}
    html = build_email_html(sel, "d", None, [], STATS)
    assert "A &lt;b&gt;bold&lt;/b&gt; &amp; DAB" in html
    assert "<b>bold</b>" not in html


def test_email_empty_day():
    html = build_email_html(EMPTY, "2026-12-10", None, [], STATS)
    assert "今日无新内容" in html


def test_email_unscored_section():
    sel = {**EMPTY, "unscored": [_item("u1", "paper", None, relevance="")]}
    html = build_email_html(sel, "d", None, ["Gemini ranking failed: quota"], STATS)
    assert "未评分" in html
    assert "Gemini ranking failed: quota" in html
    assert "🔗" not in html


def test_email_trend_section_when_given():
    html = build_email_html(SEL, "d", "**演变脉络**\n第二行", [], STATS)
    assert "本周趋势分析" in html
    assert "第二行" in html


def test_markdown_structure():
    md = build_markdown(SEL, "2026-12-10", "趋势文字", [])
    assert md.startswith("# Research Daily · 2026-12-10")
    assert "## 今日必看" in md
    assert "[Title p1](https://x/p1)" in md
    assert "🔗 和课题的关系：和 Q2 相关" in md
    assert "## 本周趋势分析" in md
    assert "<details><summary>其余候选（1 条）</summary>" in md
    assert "- [Title p3](https://x/p3) — TPEL · 3/10" in md


def test_markdown_errors_and_bracket_escape():
    sel = {**EMPTY, "papers": [_item("p1", "paper", 6, title="DAB [Part I]")]}
    md = build_markdown(sel, "d", None, ["arXiv fetch failed for core: timeout"])
    assert "> ⚠️ 本次运行有步骤失败" in md
    assert "arXiv fetch failed for core: timeout" in md
    assert "[DAB \\[Part I\\]](https://x/p1)" in md


def test_markdown_empty_day():
    md = build_markdown(EMPTY, "d", None, [])
    assert "今日无新内容" in md
    assert "<details>" not in md


@patch("reporter.smtplib.SMTP")
def test_send_email_calls_smtp(mock_smtp_class):
    server = MagicMock()
    mock_smtp_class.return_value.__enter__ = MagicMock(return_value=server)
    mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)
    send_email(html="<p>x</p>", subject="s", smtp_host="smtp.gmail.com", smtp_port=587,
               sender="a@example.com", password="p", recipients=["b@example.com"])
    server.starttls.assert_called_once()
    server.login.assert_called_once_with("a@example.com", "p")
    server.sendmail.assert_called_once()


def test_non_http_links_are_dropped():
    bad = {**_item("p1", "paper", 6), "url": "javascript:alert(1)"}
    sel = {**EMPTY, "papers": [bad]}
    html = build_email_html(sel, "d", None, [], STATS)
    md = build_markdown(sel, "d", None, [])
    assert "javascript:" not in html and "javascript:" not in md
    assert "Title p1" in html and "### Title p1" in md


def test_markdown_url_parentheses_encoded():
    item = {**_item("p1", "paper", 6), "url": "https://x/a_(b)"}
    md = build_markdown({**EMPTY, "papers": [item]}, "d", None, [])
    assert "(https://x/a_%28b%29)" in md


@patch("reporter.smtplib.SMTP")
def test_send_email_log_has_no_addresses(mock_smtp_class, caplog):
    import logging
    caplog.set_level(logging.INFO)
    server = MagicMock()
    mock_smtp_class.return_value.__enter__ = MagicMock(return_value=server)
    mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)
    send_email(html="<p>x</p>", subject="s", smtp_host="h", smtp_port=587,
               sender="a@example.com", password="p", recipients=["secret.person@example.com", "b@example.com"])
    assert "secret.person" not in caplog.text
    assert "2 recipient" in caplog.text
