"""ArXiv metadata search and fetch service."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

import httpx

ARXIV_API_URL = "https://export.arxiv.org/api/query"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "opensearch": "http://a9.com/-/spec/opensearch/1.1/", "arxiv": "http://arxiv.org/schemas/atom"}


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00")
        return datetime.fromisoformat(cleaned)
    except ValueError:
        return None


def _normalize_arxiv_id(raw_id: str | None) -> str:
    if not raw_id:
        return ""
    return raw_id.rstrip("/").split("/")[-1]


def _get_text(element: ET.Element | None, path: str) -> str | None:
    if element is None:
        return None
    node = element.find(path, ATOM_NS)
    if node is None or node.text is None:
        return None
    return node.text.strip()


def _parse_entry(entry: ET.Element) -> dict[str, Any]:
    arxiv_id = _normalize_arxiv_id(_get_text(entry, "atom:id"))
    authors = [
        author.findtext("atom:name", default="", namespaces=ATOM_NS).strip()
        for author in entry.findall("atom:author", ATOM_NS)
    ]
    authors = [author for author in authors if author]

    categories = [
        category.attrib.get("term", "").strip()
        for category in entry.findall("atom:category", ATOM_NS)
        if category.attrib.get("term")
    ]

    pdf_url = None
    abs_url = None
    for link in entry.findall("atom:link", ATOM_NS):
        href = link.attrib.get("href")
        rel = link.attrib.get("rel")
        title = link.attrib.get("title")
        if not href:
            continue
        if rel == "alternate":
            abs_url = href
        if rel == "related" and title == "pdf":
            pdf_url = href
        if link.attrib.get("type") == "application/pdf":
            pdf_url = href

    primary_category = entry.find("arxiv:primary_category", ATOM_NS)

    return {
        "arxiv_id": arxiv_id,
        "title": _get_text(entry, "atom:title") or "",
        "authors": authors,
        "summary": _get_text(entry, "atom:summary"),
        "published": _parse_datetime(_get_text(entry, "atom:published")),
        "updated": _parse_datetime(_get_text(entry, "atom:updated")),
        "primary_category": primary_category.attrib.get("term") if primary_category is not None else None,
        "categories": categories,
        "doi": _get_text(entry, "arxiv:doi"),
        "pdf_url": pdf_url,
        "abs_url": abs_url,
        "comment": _get_text(entry, "arxiv:comment"),
        "journal_ref": _get_text(entry, "arxiv:journal_ref"),
    }


async def search_papers(query: str, start: int = 0, max_results: int = 10, sort_by: str = "relevance", sort_order: str = "descending") -> dict[str, Any]:
    """Search arXiv papers by query."""
    terms = [t for t in query.split() if t]
    search_query = " AND ".join(f"all:{t}" for t in terms) if terms else "all:"
    
    params = {
        "search_query": search_query,
        "start": start,
        "max_results": max_results,
        "sortBy": sort_by,
        "sortOrder": sort_order,
    }

    async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "ResearchAssistant/1.0"}) as client:
        response = await client.get(ARXIV_API_URL, params=params)
        response.raise_for_status()

    root = ET.fromstring(response.text)
    total_results_node = root.find("opensearch:totalResults", ATOM_NS)
    total_results = int(total_results_node.text) if total_results_node is not None and total_results_node.text else 0
    entries = [
        _parse_entry(entry)
        for entry in root.findall("atom:entry", ATOM_NS)
    ]

    return {
        "query": query,
        "start": start,
        "max_results": max_results,
        "total_results": total_results,
        "results": entries,
    }


async def fetch_paper(arxiv_id: str) -> dict[str, Any] | None:
    """Fetch a single arXiv paper by arXiv identifier."""
    params = {
        "id_list": arxiv_id,
        "max_results": 1,
    }

    async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "ResearchAssistant/1.0"}) as client:
        response = await client.get(ARXIV_API_URL, params=params)
        response.raise_for_status()

    root = ET.fromstring(response.text)
    entry = root.find("atom:entry", ATOM_NS)
    if entry is None:
        return None
    return _parse_entry(entry)
