import html
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)

_SECTIONS = (
    ("must_read", "今日必看", "#c0392b"),
    ("papers", "论文", "#0057a8"),
    ("news", "工业新闻", "#0057a8"),
    ("unscored", "未评分", "#666666"),
)


def _error_banner_html(errors: list[str]) -> str:
    if not errors:
        return ""
    items = "".join(f"<li>{html.escape(str(e))}</li>" for e in errors)
    return (
        '<div style="background:#fdecea;border-left:4px solid #c0392b;'
        'padding:12px;margin-bottom:16px;">'
        '<p style="margin:0 0 6px;font-weight:bold;color:#c0392b;">'
        '&#9888; 本次运行有步骤失败，下面的内容可能不完整或缺失</p>'
        f'<ul style="margin:0;padding-left:20px;font-size:12px;color:#a94442;">{items}</ul>'
        '</div>'
    )


def _format_meta(item: dict) -> str:
    parts: list[str] = []
    source = str(item.get("source") or "").strip()
    if source:
        parts.append(source)
    date = str(item.get("date") or "").strip()
    if date:
        parts.append(date)
    score = item.get("score")
    if score is None:
        parts.append("未评分")
    else:
        parts.append(f"评分 {score}/10")
    return " · ".join(parts)


def _safe_url(url) -> str:
    """Only http(s) links reach the email / markdown."""
    url = str(url or "").strip()
    return url if url.lower().startswith(("http://", "https://")) else ""


def _md_url(url: str) -> str:
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def _escape_md_title(title: str) -> str:
    return title.replace("[", r"\[").replace("]", r"\]")


def _item_html(item: dict, border_color: str) -> str:
    title = html.escape(str(item.get("title") or ""))
    url = _safe_url(item.get("url"))
    if url:
        escaped_url = html.escape(url, quote=True)
        title_html = (
            f'<a href="{escaped_url}" style="color:#222;text-decoration:none;">'
            f"{title}</a>"
        )
    else:
        title_html = title

    meta_html = html.escape(_format_meta(item))

    summary = str(item.get("summary_zh") or "").strip()
    summary_html = (
        '<p style="margin:4px 0 0 0;font-size:13px;line-height:1.6;">'
        f"{html.escape(summary)}</p>"
        if summary
        else ""
    )

    relevance = str(item.get("relevance_zh") or "").strip()
    relevance_html = (
        '<p style="margin:6px 0 0 0;font-size:12px;color:#0057a8;">'
        f"🔗 和课题的关系：{html.escape(relevance)}</p>"
        if relevance
        else ""
    )

    return (
        f'<div style="margin-bottom:14px;padding:10px 12px;background:#f9f9f9;'
        f'border-left:3px solid {border_color};">'
        f'<p style="margin:0 0 4px 0;font-size:14px;font-weight:bold;">{title_html}</p>'
        f'<p style="margin:0;color:#666;font-size:12px;">{meta_html}</p>'
        f"{summary_html}"
        f"{relevance_html}"
        "</div>"
    )


def _section_html(items: list[dict], heading: str, color: str) -> str:
    if not items:
        return ""
    cards = "".join(_item_html(item, color) for item in items)
    return (
        f'<h3 style="color:{color};margin:20px 0 10px 0;">{html.escape(heading)}</h3>'
        f"{cards}"
    )


def build_email_html(
    selection: dict,
    date_label: str,
    trend_text: str | None,
    errors: list[str] | None,
    db_stats: dict,
) -> str:
    error_html = _error_banner_html(errors or [])

    section_blocks = [
        _section_html(selection.get(key) or [], heading, color)
        for key, heading, color in _SECTIONS
    ]
    body_html = "".join(block for block in section_blocks if block)
    if not body_html:
        body_html = '<p style="font-size:14px;color:#666;">今日无新内容。</p>'

    if trend_text is not None:
        trend_escaped = html.escape(str(trend_text)).replace("\n", "<br>")
        trend_html = (
            '<hr style="border:none;border-top:1px solid #ddd;margin:24px 0;">'
            '<h3 style="color:#0057a8;">本周趋势分析</h3>'
            f'<p style="font-size:13px;line-height:1.8;">{trend_escaped}</p>'
        )
    else:
        trend_html = ""

    papers_count = db_stats.get("papers", 0)
    news_count = db_stats.get("news", 0)

    return f"""<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;max-width:700px;margin:auto;color:#222;padding:20px;">
  <h2 style="color:#0057a8;">Research Daily · {html.escape(str(date_label))}</h2>

  {error_html}

  {body_html}

  {trend_html}

  <hr style="border:none;border-top:1px solid #ddd;margin:24px 0;">

  <p style="font-size:11px;color:#999;">库中共 {html.escape(str(papers_count))} 篇论文、{html.escape(str(news_count))} 条新闻</p>
</body>
</html>"""


def _item_markdown(item: dict) -> str:
    title = _escape_md_title(str(item.get("title") or ""))
    url = _md_url(_safe_url(item.get("url")))
    title_line = f"### [{title}]({url})" if url else f"### {title}"
    lines = [title_line, _format_meta(item)]

    summary = str(item.get("summary_zh") or "").strip()
    if summary:
        lines.append("")
        lines.append(summary)

    relevance = str(item.get("relevance_zh") or "").strip()
    if relevance:
        lines.append("")
        lines.append(f"🔗 和课题的关系：{relevance}")

    return "\n".join(lines)


def build_markdown(
    selection: dict,
    date_label: str,
    trend_text: str | None,
    errors: list[str] | None,
) -> str:
    blocks: list[str] = [f"# Research Daily · {date_label}"]

    if errors:
        error_lines = ["> ⚠️ 本次运行有步骤失败："]
        for err in errors:
            error_lines.append(f"> - {err}")
        blocks.append("\n".join(error_lines))

    has_main_items = False
    for key, heading, _ in _SECTIONS:
        items = selection.get(key) or []
        if not items:
            continue
        has_main_items = True
        rendered = "\n\n".join(_item_markdown(item) for item in items)
        blocks.append(f"## {heading}\n\n{rendered}")

    if not has_main_items:
        blocks.append("今日无新内容。")

    if trend_text is not None:
        blocks.append(f"## 本周趋势分析\n\n{trend_text}")

    rest = selection.get("rest") or []
    if rest:
        rest_lines: list[str] = []
        for item in rest:
            title = _escape_md_title(str(item.get("title") or ""))
            url = _md_url(_safe_url(item.get("url")))
            link = f"[{title}]({url})" if url else title
            source = str(item.get("source") or "").strip()
            score = item.get("score")
            score_text = "未评分" if score is None else f"{score}/10"
            meta = f"{source} · {score_text}" if source else score_text
            rest_lines.append(f"- {link} — {meta}")
        rest_body = "\n".join(rest_lines)
        blocks.append(
            f"<details><summary>其余候选（{len(rest)} 条）</summary>\n\n"
            f"{rest_body}\n\n"
            "</details>"
        )

    return "\n\n".join(blocks) + "\n"


def send_email(
    html: str,
    subject: str,
    smtp_host: str,
    smtp_port: int,
    sender: str,
    password: str,
    recipients: list[str],
) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.ehlo()
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, recipients, msg.as_string())
    logger.info("Email sent to %d recipient(s)", len(recipients))
