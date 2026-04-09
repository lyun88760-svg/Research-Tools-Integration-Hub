import json
import re

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.literature import LiteratureReference
from app.models.literature_ai_summary import LiteratureAISummary
from app.schemas.literature import LiteratureAISummaryResponse
from app.services.literature_ai_service import generate_summary, summary_to_cache


def build_tags_json(*values: str) -> str | None:
    tags = [value for value in values if value]
    return json.dumps(tags, ensure_ascii=False) if tags else None


class LiteratureCRUD:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _summary_row_to_response(self, summary_row: LiteratureAISummary) -> LiteratureAISummaryResponse:
        def _parse_list(value: str | None) -> list[str]:
            if not value:
                return []
            try:
                parsed = json.loads(value)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed if str(item).strip()]
            except Exception:
                pass
            return [part.strip() for part in value.split(",") if part.strip()]

        return LiteratureAISummaryResponse(
            reference_id=summary_row.reference_id,
            locale=summary_row.locale,  # type: ignore[arg-type]
            summary=summary_row.summary,
            key_points=_parse_list(summary_row.key_points),
            keywords=_parse_list(summary_row.keywords),
            takeaways=_parse_list(summary_row.takeaways),
            limitations=_parse_list(summary_row.limitations),
            model_name=summary_row.model_name,
            generated_at=summary_row.generated_at,
        )

    async def generate_or_get_summary(
        self,
        reference: LiteratureReference,
        *,
        locale: str,
        force: bool,
        created_by: int,
    ) -> tuple[LiteratureAISummaryResponse, bool]:
        stmt = select(LiteratureAISummary).where(
            LiteratureAISummary.reference_id == reference.id,
            LiteratureAISummary.locale == locale,
        )
        cached = (await self.db.execute(stmt)).scalar_one_or_none()
        if cached and not force:
            return self._summary_row_to_response(cached), True

        if not reference.abstract and not reference.title:
            raise HTTPException(status_code=400, detail="Reference lacks text to summarize")

        generated = await generate_summary(reference, locale=locale)
        cache_values = summary_to_cache(generated, created_by=created_by)

        if cached:
            cached.summary = cache_values["summary"]
            cached.key_points = cache_values["key_points"]
            cached.keywords = cache_values["keywords"]
            cached.takeaways = cache_values["takeaways"]
            cached.limitations = cache_values["limitations"]
            cached.model_name = cache_values["model_name"]
            cached.created_by = cache_values["created_by"]
        else:
            cached = LiteratureAISummary(**cache_values)
            self.db.add(cached)

        await self.db.commit()
        await self.db.refresh(cached)
        return self._summary_row_to_response(cached), False

    def _normalize_title(self, value: str | None) -> str:
        if not value:
            return ""
        return re.sub(r"[^a-z0-9]+", "", value.lower())

    def _extract_json_tags(self, tags: str | None) -> list[str]:
        if not tags:
            return []
        try:
            parsed = json.loads(tags)
            if isinstance(parsed, list):
                return [str(item) for item in parsed if str(item).strip()]
        except Exception:
            pass
        return [part.strip() for part in tags.split(",") if part.strip()]

    def _tags_with_arxiv_id(self, tags: str | None, arxiv_id: str) -> bool:
        normalized = arxiv_id.lower()
        return any(tag.lower() == f"arxiv:{normalized}" for tag in self._extract_json_tags(tags))

    async def find_duplicate_reference(
        self,
        tool_id: int,
        title: str,
        doi: str | None = None,
        arxiv_id: str | None = None,
    ) -> LiteratureReference | None:
        stmt = select(LiteratureReference).where(LiteratureReference.tool_id == tool_id)
        references = (await self.db.execute(stmt)).scalars().all()

        normalized_title = self._normalize_title(title)
        normalized_doi = doi.strip().lower() if doi else None
        normalized_arxiv = arxiv_id.strip().lower() if arxiv_id else None

        for reference in references:
            if normalized_doi and reference.doi and reference.doi.strip().lower() == normalized_doi:
                return reference
            if normalized_arxiv and self._tags_with_arxiv_id(reference.tags, normalized_arxiv):
                return reference
            if normalized_title and self._normalize_title(reference.title) == normalized_title:
                return reference

        return None

    def _merge_reference_fields(
        self,
        reference: LiteratureReference,
        *,
        title: str,
        authors: str | None = None,
        year: int | None = None,
        venue: str | None = None,
        doi: str | None = None,
        url: str | None = None,
        abstract: str | None = None,
        tags: str | None = None,
    ) -> bool:
        updated = False
        incoming = {
            "title": title,
            "authors": authors,
            "year": year,
            "venue": venue,
            "doi": doi,
            "url": url,
            "abstract": abstract,
            "tags": tags,
        }
        for key, value in incoming.items():
            if value is None or value == "":
                continue
            current = getattr(reference, key)
            if current in (None, ""):
                setattr(reference, key, value)
                updated = True
        return updated

    async def create_or_update_reference(
        self,
        tool_id: int,
        *,
        title: str,
        authors: str | None = None,
        year: int | None = None,
        venue: str | None = None,
        doi: str | None = None,
        url: str | None = None,
        abstract: str | None = None,
        tags: str | None = None,
        created_by: int | None = None,
        arxiv_id: str | None = None,
    ) -> LiteratureReference:
        duplicate = await self.find_duplicate_reference(tool_id, title, doi=doi, arxiv_id=arxiv_id)
        if duplicate:
            if self._merge_reference_fields(
                duplicate,
                title=title,
                authors=authors,
                year=year,
                venue=venue,
                doi=doi,
                url=url,
                abstract=abstract,
                tags=tags,
            ):
                await self.db.commit()
                await self.db.refresh(duplicate)
            return duplicate

        reference = LiteratureReference(
            tool_id=tool_id,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            url=url,
            abstract=abstract,
            tags=tags,
            created_by=created_by,
        )
        self.db.add(reference)
        await self.db.commit()
        await self.db.refresh(reference)
        return reference
