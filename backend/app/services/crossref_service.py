"""Crossref metadata lookup service."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx
import re

CROSSREF_API_BASE = "https://api.crossref.org"


def _normalize_doi(value: str) -> str:
    value = value.strip()
    value = value.removeprefix("https://doi.org/")
    value = value.removeprefix("http://doi.org/")
    value = value.removeprefix("doi:")
    return value.strip()


def _extract_date(parts: list[list[int]] | None) -> datetime | None:
    if not parts:
        return None
    first = parts[0]
    if not first:
        return None
    year = first[0]
    month = first[1] if len(first) > 1 else 1
    day = first[2] if len(first) > 2 else 1
    try:
        return datetime(year, month, day)
    except ValueError:
        return None


def _coerce_authors(author_items: list[dict[str, Any]] | None) -> list[str]:
    authors: list[str] = []
    for author in author_items or []:
        family = (author.get("family") or "").strip()
        given = (author.get("given") or "").strip()
        if family and given:
            authors.append(f"{given} {family}")
        elif family:
            authors.append(family)
        elif given:
            authors.append(given)
    return authors


def _strip_markup(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = re.sub(r"<[^>]+>", " ", value)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip() or None


async def fetch_work(doi: str) -> dict[str, Any] | None:
    """Fetch a DOI record from Crossref."""
    normalized = _normalize_doi(doi)
    if not normalized:
        return None

    url = f"{CROSSREF_API_BASE}/works/{normalized}"
    headers = {"User-Agent": "ResearchAssistant/1.0"}

    async with httpx.AsyncClient(timeout=20.0, headers=headers) as client:
        response = await client.get(url)
        if response.status_code == 404:
            return None
        response.raise_for_status()

    payload = response.json().get("message", {})
    titles = payload.get("title") or []
    title = titles[0].strip() if titles else ""
    container_titles = payload.get("container-title") or []
    venue = container_titles[0].strip() if container_titles else None
    doi_value = payload.get("DOI") or normalized
    url_value = payload.get("URL")
    authors = _coerce_authors(payload.get("author"))
    published = _extract_date((payload.get("published") or {}).get("date-parts"))
    updated = _extract_date((payload.get("updated") or {}).get("date-parts"))
    abstract = payload.get("abstract")

    return {
        "doi": doi_value,
        "title": title,
        "authors": authors,
        "venue": venue,
        "url": url_value,
        "published": published,
        "updated": updated,
        "abstract": _strip_markup(abstract),
        "type": payload.get("type"),
        "publisher": payload.get("publisher"),
        "journal_ref": payload.get("short-container-title", [None])[0] if payload.get("short-container-title") else None,
    }
