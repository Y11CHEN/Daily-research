import json
import logging
import re
import time

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


def _parse_json_array(text: str) -> list:
    """Extract the first JSON array from a response that may contain markdown fences or prose."""
    start = text.find("[")
    end = text.rfind("]") + 1
    if start == -1 or end == 0:
        raise ValueError("No JSON array found in response")
    return json.loads(text[start:end])


def _first_sentence(text: str) -> str:
    text = " ".join((text or "").split())
    m = re.match(r"(.+?[.!?。！？])(\s|$)", text)
    return m.group(1) if m else text[:200]


def _coerce_score(value) -> int | None:
    try:
        score = int(float(value))
    except (TypeError, ValueError):
        return None
    return max(0, min(10, score))


_RANK_PROMPT = """\
你是研究生的科研助理。根据下面的研究档案，给每一条候选（论文或工业新闻）打分，并写中文说明。

研究档案：
{research_profile}

评分标准（0–10 的整数）：
- 9–10：直接回答档案里列出的研究问题，或是档案关注领域的重要工业动态
- 7–8：高度相关，值得当天读
- 5–6：相关但间接，例如其他应用场景里的同类方法，可以借鉴
- 0–4：基本无关

只返回 JSON 数组，不要 markdown、不要代码块、不要其他文字。每条候选对应一个对象：
{{"id": "<候选的 id>", "score": <0-10 的整数>, "summary_zh": "<2-3 句中文：做了什么、关键结果>", "relevance_zh": "<一句中文：和档案里哪个问题有关、为什么>"}}

候选：
{items_text}
"""


def _generate(client, model: str, contents: str, json_output: bool = False) -> str:
    kwargs = {"model": model, "contents": contents}
    if json_output:
        kwargs["config"] = types.GenerateContentConfig(response_mime_type="application/json")
    try:
        return client.models.generate_content(**kwargs).text
    except Exception as e:
        logger.warning("Gemini call failed, retrying in 30 s: %s", e)
        time.sleep(30)
        return client.models.generate_content(**kwargs).text


def rank_items(items: list[dict], research_profile: str, api_key: str, model: str) -> list[dict]:
    if not items:
        return []

    items_text = "\n\n".join(
        f"id: {i['id']}\n类型: {'论文' if i['kind'] == 'paper' else '新闻'}\n"
        f"来源: {i['source']}\n标题: {i['title']}\n内容: {i['text']}"
        for i in items
    )
    prompt = _RANK_PROMPT.format(research_profile=research_profile, items_text=items_text)

    results: dict[str, dict] = {}
    try:
        client = genai.Client(api_key=api_key)
        parsed = _parse_json_array(_generate(client, model, prompt, json_output=True))
        results = {str(r.get("id")): r for r in parsed if isinstance(r, dict)}
    except Exception as e:
        logger.error("Gemini ranking failed: %s", e)

    ranked = []
    for item in items:
        r = results.get(item["id"])
        if r is None:
            ranked.append({**item, "score": None,
                           "summary_zh": _first_sentence(item["text"]), "relevance_zh": ""})
        else:
            ranked.append({**item, "score": _coerce_score(r.get("score")),
                           "summary_zh": str(r.get("summary_zh", "")).strip() or _first_sentence(item["text"]),
                           "relevance_zh": str(r.get("relevance_zh", "")).strip()})
    return ranked


_TREND_PROMPT = """\
你是这些论文所属研究方向的专家。

本周新论文：
{new_papers_text}

过去两年的相关论文（共 {hist_count} 篇）：
{hist_papers_text}

用中文写一段简洁的研究趋势分析，严格包含以下小节：

**演变脉络**（3–5 句）：这个方向是怎么发展过来的？引用具体论文标题。

**方向一**：最可能的下一个研究方向，给出已有工作的证据。

**方向二**：第二个值得关注的方向，给出证据。

**方向三**：第三个值得关注的方向。

要具体，下结论时引用真实的论文标题。
"""


def analyze_trends(new_papers: list[dict], historical_papers: list[dict], api_key: str, model: str) -> str:
    new_text = "\n".join(f"- {p['title']} ({p['venue']}, {p['year']})" for p in new_papers) or "（本周没有）"
    hist_text = "\n".join(
        f"- {p['title']} ({p['venue']}, {p['year']})"
        for p in sorted(historical_papers, key=lambda x: x["year"], reverse=True)[:80]
    )
    try:
        client = genai.Client(api_key=api_key)
        text = _generate(client, model, _TREND_PROMPT.format(
            new_papers_text=new_text,
            hist_count=len(historical_papers),
            hist_papers_text=hist_text,
        ))
        return text.strip()
    except Exception as e:
        logger.error("Gemini trend analysis failed: %s", e)
        return "本周趋势分析暂不可用（API 出错）。"
