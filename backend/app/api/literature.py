"""Literature references API."""

import json
import re

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select

from app.core.security import TokenData, get_current_user
from app.db.database import async_session_maker
from app.models.literature import LiteratureReference
from app.models.literature_ai_summary import LiteratureAISummary
from app.models.tool import Tool
from app.models.user import User
from app.schemas.literature import (
    ArxivPaper,
    ArxivSearchResponse,
    LiteratureAISummaryBatchItem,
    LiteratureAISummaryBatchRequest,
    LiteratureAISummaryBatchResponse,
    LiteratureAISummaryRequest,
    LiteratureAISummaryResponse,
    LiteratureReferenceCreate,
    LiteratureReferenceListResponse,
    LiteratureReferenceResponse,
    LiteratureResolveRequest,
    LiteratureResolveResponse,
    LiteratureReferenceUpdate,
)
from app.services.arxiv_service import fetch_paper, search_papers
from app.services.crossref_service import fetch_work
from app.services.literature_ai_service import generate_summary, summary_to_cache
from app.api.dependencies import get_current_user_optional

router = APIRouter(prefix="/api", tags=["literature"])


def _to_response(reference: LiteratureReference, username: str | None = None) -> LiteratureReferenceResponse:
    return LiteratureReferenceResponse(
        id=reference.id,
        tool_id=reference.tool_id,
        title=reference.title,
        authors=reference.authors,
        year=reference.year,
        venue=reference.venue,
        doi=reference.doi,
        url=reference.url,
        abstract=reference.abstract,
        tags=reference.tags,
        created_by=reference.created_by,
        created_by_username=username,
        created_at=reference.created_at,
        updated_at=reference.updated_at,
    )


from app.crud.crud_literature import LiteratureCRUD, build_tags_json


@router.get("/tools/{tool_id}/literature", response_model=LiteratureReferenceListResponse)
async def list_literature_references(
    tool_id: int,
    year: int | None = Query(None),
):
    """List literature references for a tool."""
    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        stmt = (
            select(LiteratureReference, User.username)
            .outerjoin(User, User.id == LiteratureReference.created_by)
            .where(LiteratureReference.tool_id == tool_id)
            .order_by(LiteratureReference.year.is_(None), LiteratureReference.year.desc(), LiteratureReference.created_at.desc())
        )
        if year is not None:
            stmt = stmt.where(LiteratureReference.year == year)

        rows = (await db.execute(stmt)).all()

    references = [_to_response(reference, username) for reference, username in rows]
    return LiteratureReferenceListResponse(references=references, total=len(references))


@router.get("/literature/{reference_id}", response_model=LiteratureReferenceResponse)
async def get_literature_reference(reference_id: int):
    """Get a single literature reference."""
    async with async_session_maker() as db:
        stmt = (
            select(LiteratureReference, User.username)
            .outerjoin(User, User.id == LiteratureReference.created_by)
            .where(LiteratureReference.id == reference_id)
        )
        row = (await db.execute(stmt)).first()
        if not row:
            raise HTTPException(status_code=404, detail="Reference not found")

    reference, username = row
    return _to_response(reference, username)


@router.post("/tools/{tool_id}/literature", response_model=LiteratureReferenceResponse)
async def create_literature_reference(
    tool_id: int,
    payload: LiteratureReferenceCreate,
    current_user: TokenData = Depends(get_current_user),
):
    """Create a literature reference for a tool."""
    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        reference = await LiteratureCRUD(db).create_or_update_reference(
            tool_id,
            title=payload.title.strip(),
            authors=payload.authors.strip() if payload.authors else None,
            year=payload.year,
            venue=payload.venue.strip() if payload.venue else None,
            doi=payload.doi.strip() if payload.doi else None,
            url=payload.url.strip() if payload.url else None,
            abstract=payload.abstract.strip() if payload.abstract else None,
            tags=payload.tags.strip() if payload.tags else None,
            created_by=current_user.user_id,
        )

        creator = await db.get(User, reference.created_by) if reference.created_by else None
        username = creator.username if creator else None

    return _to_response(reference, username)


@router.put("/literature/{reference_id}", response_model=LiteratureReferenceResponse)
async def update_literature_reference(
    reference_id: int,
    payload: LiteratureReferenceUpdate,
    current_user: TokenData = Depends(get_current_user),
):
    """Update a literature reference. Only creator or admin can update."""
    async with async_session_maker() as db:
        reference = await db.get(LiteratureReference, reference_id)
        if not reference:
            raise HTTPException(status_code=404, detail="Reference not found")

        if current_user.role != "admin" and reference.created_by != current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only edit your own references",
            )

        updates = payload.model_dump(exclude_unset=True)
        for key, value in updates.items():
            if isinstance(value, str):
                value = value.strip() or None
            setattr(reference, key, value)

        await db.commit()
        await db.refresh(reference)

        creator = await db.get(User, reference.created_by) if reference.created_by else None
        username = creator.username if creator else None

    return _to_response(reference, username)


@router.delete("/literature/{reference_id}")
async def delete_literature_reference(
    reference_id: int,
    current_user: TokenData = Depends(get_current_user),
):
    """Delete a literature reference. Only creator or admin can delete."""
    async with async_session_maker() as db:
        reference = await db.get(LiteratureReference, reference_id)
        if not reference:
            raise HTTPException(status_code=404, detail="Reference not found")

        if current_user.role != "admin" and reference.created_by != current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete your own references",
            )

        await db.delete(reference)
        await db.commit()

    return {"status": "success", "message": "Reference deleted"}


@router.get("/literature/arxiv/search", response_model=ArxivSearchResponse)
async def search_arxiv(
    q: str = Query(..., min_length=1, description="Search query"),
    start: int = Query(0, ge=0),
    max_results: int = Query(10, ge=1, le=50),
    sort_by: str = Query("relevance"),
    sort_order: str = Query("descending"),
):
    """Search arXiv papers."""
    try:
        payload = await search_papers(
            query=q.strip(),
            start=start,
            max_results=max_results,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return ArxivSearchResponse(**payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"arXiv search failed: {exc}") from exc


@router.post("/arxiv/resolve", response_model=LiteratureResolveResponse)
async def resolve_arxiv_input(
    payload: LiteratureResolveRequest,
    tool_id: int = Query(..., ge=1),
    current_user: TokenData | None = Depends(get_current_user_optional),
):
    """Resolve a literature input as arXiv ID, DOI, or keyword search."""
    raw_query = payload.query.strip()
    if not raw_query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    normalized = raw_query
    if normalized.startswith("https://doi.org/") or normalized.startswith("http://doi.org/") or normalized.lower().startswith("doi:"):
        normalized = normalized.split(":", 1)[-1] if normalized.lower().startswith("doi:") else normalized
        normalized = normalized.replace("https://doi.org/", "").replace("http://doi.org/", "")

    arxiv_match = re.search(r"(?:arxiv:)?(?P<id>\d{4}\.\d{4,5}(?:v\d+)?|[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)", raw_query, re.IGNORECASE)
    doi_like = re.fullmatch(r"10\.\d{4,9}/\S+", normalized, re.IGNORECASE)

    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        if doi_like:
            if not current_user:
                raise HTTPException(status_code=401, detail="Authentication required for import")
            paper = await fetch_work(normalized)
            if not paper:
                raise HTTPException(status_code=404, detail="DOI not found in Crossref")

            reference = await LiteratureCRUD(db).create_or_update_reference(
                tool_id,
                title=paper["title"],
                authors=", ".join(paper["authors"]) if paper.get("authors") else None,
                year=paper["published"].year if paper.get("published") else None,
                venue=paper.get("venue"),
                doi=paper.get("doi"),
                url=paper.get("url"),
                abstract=paper.get("abstract"),
                tags=build_tags_json("source:crossref", f"doi:{paper.get('doi')}" if paper.get("doi") else ""),
                created_by=current_user.user_id,
            )
            creator = await db.get(User, reference.created_by) if reference.created_by else None
            return LiteratureResolveResponse(
                mode="imported",
                input=raw_query,
                source="crossref",
                reference=_to_response(reference, creator.username if creator else None),
            )

        if arxiv_match:
            if not current_user:
                raise HTTPException(status_code=401, detail="Authentication required for import")
            arxiv_id = arxiv_match.group("id")
            paper = await fetch_paper(arxiv_id)
            if not paper:
                raise HTTPException(status_code=404, detail="arXiv paper not found")

            reference = await LiteratureCRUD(db).create_or_update_reference(
                tool_id,
                title=paper["title"],
                authors=", ".join(paper["authors"]) if paper.get("authors") else None,
                year=paper["published"].year if paper.get("published") else None,
                venue="arXiv",
                doi=paper.get("doi"),
                url=paper.get("abs_url"),
                abstract=paper.get("summary"),
                tags=build_tags_json(*(paper.get("categories") or []), f"arXiv:{paper['arxiv_id']}", "source:arxiv"),
                created_by=current_user.user_id,
                arxiv_id=arxiv_id,
            )
            creator = await db.get(User, reference.created_by) if reference.created_by else None
            return LiteratureResolveResponse(
                mode="imported",
                input=raw_query,
                source="arxiv",
                reference=_to_response(reference, creator.username if creator else None),
            )

    try:
        results = await search_papers(query=raw_query, max_results=8)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
        
    return LiteratureResolveResponse(
        mode="search",
        input=raw_query,
        source="arxiv",
        results=[ArxivPaper(**item) for item in results["results"]],
        total_results=results["total_results"],
    )


@router.post("/tools/{tool_id}/literature/import/arxiv", response_model=LiteratureReferenceResponse)
async def import_arxiv_reference(
    tool_id: int,
    arxiv_id: str = Query(..., min_length=1),
    current_user: TokenData = Depends(get_current_user),
):
    """Import an arXiv paper as a literature reference."""
    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        paper = await fetch_paper(arxiv_id.strip())
        if not paper:
            raise HTTPException(status_code=404, detail="arXiv paper not found")

        title = paper["title"].strip()
        authors = ", ".join(paper["authors"]) if paper.get("authors") else None
        year = paper["published"].year if paper.get("published") else None
        venue = "arXiv"
        url = paper.get("abs_url")
        abstract = paper.get("summary")
        tags = build_tags_json(
            *(paper.get("categories") or []),
            f"arXiv:{paper['arxiv_id']}",
            "source:arxiv",
        )

        reference = await LiteratureCRUD(db).create_or_update_reference(
            tool_id=tool_id,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=paper.get("doi"),
            url=url,
            abstract=abstract,
            tags=tags,
            created_by=current_user.user_id,
            arxiv_id=paper["arxiv_id"],
        )

        creator = await db.get(User, reference.created_by) if reference.created_by else None
        username = creator.username if creator else None

    return _to_response(reference, username)


@router.post("/literature/{reference_id}/ai-summary", response_model=LiteratureAISummaryResponse)
async def generate_literature_ai_summary(
    reference_id: int,
    payload: LiteratureAISummaryRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """Generate or return a cached AI summary for a literature reference."""
    try:
        async with async_session_maker() as db:
            reference = await db.get(LiteratureReference, reference_id)
            if not reference:
                raise HTTPException(status_code=404, detail="Reference not found")
            summary, _cached = await LiteratureCRUD(db).generate_or_get_summary(
                reference,
                locale=payload.locale,
                force=payload.force,
                created_by=current_user.user_id,
            )
            return summary
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI summary generation failed: {exc}") from exc


@router.post("/tools/{tool_id}/literature/ai-summary/batch", response_model=LiteratureAISummaryBatchResponse)
async def generate_literature_ai_summary_batch(
    tool_id: int,
    payload: LiteratureAISummaryBatchRequest,
    current_user: TokenData = Depends(get_current_user),
):
    """Generate AI summaries for multiple literature references."""
    try:
        async with async_session_maker() as db:
            tool = await db.get(Tool, tool_id)
            if not tool:
                raise HTTPException(status_code=404, detail="Tool not found")

            stmt = select(LiteratureReference).where(LiteratureReference.tool_id == tool_id)
            if payload.reference_ids:
                stmt = stmt.where(LiteratureReference.id.in_(payload.reference_ids))
            stmt = stmt.order_by(LiteratureReference.year.is_(None), LiteratureReference.year.desc(), LiteratureReference.created_at.desc())
            references = (await db.execute(stmt)).scalars().all()

            items: list[LiteratureAISummaryBatchItem] = []
            cached_count = 0
            for reference in references:
                summary, cached = await LiteratureCRUD(db).generate_or_get_summary(
                    reference,
                    locale=payload.locale,
                    force=payload.force,
                    created_by=current_user.user_id,
                )
                items.append(
                    LiteratureAISummaryBatchItem(
                        reference_id=reference.id,
                        summary=summary,
                        cached=cached,
                    )
                )
                if cached:
                    cached_count += 1

            return LiteratureAISummaryBatchResponse(
                locale=payload.locale,
                total=len(references),
                processed=len(items),
                cached=cached_count,
                items=items,
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Batch AI summary generation failed: {exc}") from exc
