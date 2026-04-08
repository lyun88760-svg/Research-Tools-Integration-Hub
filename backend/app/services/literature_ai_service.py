"""AI summary generation for literature references."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

import openai

from app.core.config import settings
from app.models.literature import LiteratureReference
from app.models.literature_ai_summary import LiteratureAISummary
from app.schemas.literature import LiteratureAISummaryResponse
from app.services.rag_service import get_openai_config


def _strip_markup(text: str | None) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _parse_json_object(text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("AI response did not contain JSON")
    return json.loads(match.group())


def _coerce_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [part.strip() for part in value.split("\n") if part.strip()]
    return []


def _build_reference_context(reference: LiteratureReference) -> str:
    parts = [
        f"Title: {reference.title}",
        f"Authors: {reference.authors or 'Unknown'}",
        f"Year: {reference.year or 'Unknown'}",
        f"Venue: {reference.venue or 'Unknown'}",
        f"DOI: {reference.doi or 'Unknown'}",
        f"URL: {reference.url or 'Unknown'}",
        f"Abstract: {_strip_markup(reference.abstract)}",
        f"Tags: {reference.tags or '[]'}",
    ]
    return "\n".join(parts)


async def generate_summary(reference: LiteratureReference, locale: str = "zh") -> LiteratureAISummaryResponse:
    """Generate a structured AI summary for a literature reference."""
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OpenAI API key not configured")

    api_key, api_base = await get_openai_config()
    client = openai.AsyncOpenAI(api_key=api_key, base_url=api_base or settings.OPENAI_API_BASE)

    context = _build_reference_context(reference)
    if locale == "en":
        prompt = f"""Summarize the following academic paper in JSON.

Return ONLY JSON with this schema:
{{
  "summary": "1-3 concise paragraphs",
  "key_points": ["point 1", "point 2", "point 3"],
  "keywords": ["keyword1", "keyword2", "keyword3"],
  "takeaways": ["practical takeaway 1", "practical takeaway 2"],
  "limitations": ["limitation 1", "limitation 2"]
}}

Paper context:
{context}
"""
        system_prompt = "You are a careful research assistant that summarizes academic papers accurately."
    else:
        prompt = f"""请根据下面的论文信息，用中文生成结构化概括。

只返回 JSON，格式如下：
{{
  "summary": "1-3 段中文概括",
  "key_points": ["要点1", "要点2", "要点3"],
  "keywords": ["关键词1", "关键词2", "关键词3"],
  "takeaways": ["可操作结论1", "可操作结论2"],
  "limitations": ["局限1", "局限2"]
}}

论文信息：
{context}
"""
        system_prompt = "你是一个严谨的科研助手，擅长准确概括学术论文。"

    response = await client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=900,
    )

    raw_text = response.choices[0].message.content or ""
    parsed = _parse_json_object(raw_text)

    return LiteratureAISummaryResponse(
        reference_id=reference.id,
        locale=locale,  # type: ignore[arg-type]
        summary=str(parsed.get("summary", "")).strip(),
        key_points=_coerce_list(parsed.get("key_points")),
        keywords=_coerce_list(parsed.get("keywords")),
        takeaways=_coerce_list(parsed.get("takeaways")),
        limitations=_coerce_list(parsed.get("limitations")),
        model_name=settings.OPENAI_MODEL,
        generated_at=datetime.now(timezone.utc),
    )


def summary_to_cache(
    summary: LiteratureAISummaryResponse,
    *,
    created_by: int | None = None,
) -> dict[str, Any]:
    """Convert generated summary to cache row values."""
    return {
        "reference_id": summary.reference_id,
        "locale": summary.locale,
        "summary": summary.summary,
        "key_points": json.dumps(summary.key_points, ensure_ascii=False),
        "keywords": json.dumps(summary.keywords, ensure_ascii=False),
        "takeaways": json.dumps(summary.takeaways, ensure_ascii=False),
        "limitations": json.dumps(summary.limitations, ensure_ascii=False),
        "model_name": summary.model_name,
        "created_by": created_by,
    }
