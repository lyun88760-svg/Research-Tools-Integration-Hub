"""White-box and black-box tests for literature features."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

from app.api import literature as literature_api
from app.models.literature import LiteratureReference
from app.models.literature_ai_summary import LiteratureAISummary
from app.schemas.literature import LiteratureAISummaryResponse
import app.services.literature_ai_service as literature_ai_service
from app.services.literature_ai_service import generate_summary, summary_to_cache


FAKE_SUMMARY_PAYLOAD = json.dumps(
    {
        "summary": "A concise summary of the paper.",
        "key_points": ["point one", "point two"],
        "keywords": ["llm", "rag"],
        "takeaways": ["takeaway one"],
        "limitations": ["limitation one"],
    }
)


async def _create_reference(db_session, *, title: str = "Paper Title", doi: str | None = None) -> LiteratureReference:
    reference = LiteratureReference(
        tool_id=1,
        title=title,
        authors="Alice, Bob",
        year=2025,
        venue="Test Venue",
        doi=doi,
        url="https://example.com/paper",
        abstract="This is a test abstract.",
        tags=json.dumps(["source:test"]),
        created_by=1,
    )
    db_session.add(reference)
    await db_session.commit()
    await db_session.refresh(reference)
    return reference


class TestLiteratureWhiteBox:
    @pytest.mark.asyncio
    async def test_generate_summary_parses_model_json(self, monkeypatch, populated_test_db):
        monkeypatch.setattr(literature_ai_service.settings, "OPENAI_API_KEY", "test-key", raising=False)

        class FakeAsyncOpenAI:
            def __init__(self, *args, **kwargs):
                self.chat = SimpleNamespace(
                    completions=SimpleNamespace(
                        create=AsyncMock(
                            return_value=SimpleNamespace(
                                choices=[
                                    SimpleNamespace(
                                        message=SimpleNamespace(content=FAKE_SUMMARY_PAYLOAD)
                                    )
                                ]
                            )
                        )
                    )
                )

        monkeypatch.setattr(literature_ai_service.openai, "AsyncOpenAI", FakeAsyncOpenAI)

        async with populated_test_db() as db:
            reference = await _create_reference(db, title="White-box Paper")

        result = await generate_summary(reference, locale="en")

        assert result.reference_id == reference.id
        assert result.locale == "en"
        assert result.summary == "A concise summary of the paper."
        assert result.key_points == ["point one", "point two"]
        assert result.keywords == ["llm", "rag"]
        assert result.takeaways == ["takeaway one"]
        assert result.limitations == ["limitation one"]

    @pytest.mark.asyncio
    async def test_generate_or_get_summary_uses_cache(self, monkeypatch, populated_test_db):
        generated = LiteratureAISummaryResponse(
            reference_id=0,
            locale="zh",
            summary="cached summary",
            key_points=["k1"],
            keywords=["kw1"],
            takeaways=["t1"],
            limitations=["l1"],
            model_name="test-model",
            generated_at=datetime.now(timezone.utc),
        )

        async with populated_test_db() as db:
            reference = await _create_reference(db, title="Cache Paper")

        fake_generate = AsyncMock(return_value=generated.model_copy(update={"reference_id": reference.id}))
        monkeypatch.setattr(literature_api, "generate_summary", fake_generate)

        async with populated_test_db() as db:
            first, first_cached = await literature_api._generate_or_get_summary(
                db,
                reference,
                locale="zh",
                force=False,
                created_by=1,
            )
            second, second_cached = await literature_api._generate_or_get_summary(
                db,
                reference,
                locale="zh",
                force=False,
                created_by=1,
            )

            stmt = select(LiteratureAISummary).where(
                LiteratureAISummary.reference_id == reference.id,
                LiteratureAISummary.locale == "zh",
            )
            cached_row = (await db.execute(stmt)).scalar_one()

        assert first.summary == "cached summary"
        assert first_cached is False
        assert second.summary == "cached summary"
        assert second_cached is True
        assert fake_generate.await_count == 1
        assert cached_row.summary == "cached summary"
        assert cached_row.model_name == "test-model"

    def test_summary_to_cache_serializes_lists(self):
        summary = LiteratureAISummaryResponse(
            reference_id=9,
            locale="en",
            summary="Summary",
            key_points=["a", "b"],
            keywords=["c"],
            takeaways=["d"],
            limitations=["e"],
            model_name="test-model",
            generated_at=datetime.now(timezone.utc),
        )

        cached = summary_to_cache(summary, created_by=7)

        assert cached["reference_id"] == 9
        assert cached["locale"] == "en"
        assert json.loads(cached["key_points"]) == ["a", "b"]
        assert json.loads(cached["keywords"]) == ["c"]
        assert json.loads(cached["takeaways"]) == ["d"]
        assert json.loads(cached["limitations"]) == ["e"]
        assert cached["created_by"] == 7


class TestLiteratureBlackBox:
    @pytest.mark.asyncio
    async def test_create_reference_and_deduplicate(self, populated_api_client, user_auth_headers):
        create_payload = {
            "title": "Black Box Paper",
            "authors": "Alice, Bob",
            "year": 2025,
            "venue": "Test Venue",
            "doi": "10.1000/test-doi",
            "url": "https://example.com/paper",
            "abstract": "A black-box paper.",
            "tags": "[]",
        }

        first = await populated_api_client.post("/api/tools/1/literature", headers=user_auth_headers, json=create_payload)
        assert first.status_code == 200

        second = await populated_api_client.post("/api/tools/1/literature", headers=user_auth_headers, json=create_payload)
        assert second.status_code == 200
        assert second.json()["id"] == first.json()["id"]

        listing = await populated_api_client.get("/api/tools/1/literature")
        assert listing.status_code == 200
        assert listing.json()["total"] == 1

    @pytest.mark.asyncio
    async def test_ai_summary_endpoint_and_batch_cache(self, monkeypatch, populated_api_client, user_auth_headers):
        async def fake_generate(reference, locale="zh"):
            return LiteratureAISummaryResponse(
                reference_id=reference.id,
                locale=locale,
                summary=f"{locale}-summary-{reference.id}",
                key_points=["k1", "k2"],
                keywords=["kw"],
                takeaways=["t1"],
                limitations=["l1"],
                model_name="test-model",
                generated_at=datetime.now(timezone.utc),
            )

        monkeypatch.setattr(literature_api, "generate_summary", fake_generate)

        create_one = await populated_api_client.post(
            "/api/tools/1/literature",
            headers=user_auth_headers,
            json={"title": "Summary Paper 1", "abstract": "A1"},
        )
        create_two = await populated_api_client.post(
            "/api/tools/1/literature",
            headers=user_auth_headers,
            json={"title": "Summary Paper 2", "abstract": "A2"},
        )
        assert create_one.status_code == 200
        assert create_two.status_code == 200

        summary_response = await populated_api_client.post(
            f"/api/literature/{create_one.json()['id']}/ai-summary",
            headers=user_auth_headers,
            json={"locale": "en", "force": False},
        )
        assert summary_response.status_code == 200
        assert summary_response.json()["summary"] == f"en-summary-{create_one.json()['id']}"

        batch_response = await populated_api_client.post(
            "/api/tools/1/literature/ai-summary/batch",
            headers=user_auth_headers,
            json={"locale": "en", "force": False},
        )
        assert batch_response.status_code == 200
        payload = batch_response.json()
        assert payload["locale"] == "en"
        assert payload["total"] >= 2
        assert payload["processed"] == payload["total"]
        assert payload["cached"] >= 1
        assert len(payload["items"]) == payload["total"]

    @pytest.mark.asyncio
    async def test_arxiv_resolve_search_and_import_flow(self, monkeypatch, populated_api_client, user_auth_headers):
        async def fake_search_papers(*args, **kwargs):
            return {
                "query": kwargs.get("query", ""),
                "start": 0,
                "max_results": 8,
                "total_results": 1,
                "results": [
                    {
                        "arxiv_id": "2501.00001",
                        "title": "Search Result Paper",
                        "authors": ["Alice", "Bob"],
                        "summary": "Search summary",
                        "published": None,
                        "updated": None,
                        "primary_category": "cs.AI",
                        "categories": ["cs.AI"],
                        "doi": None,
                        "pdf_url": None,
                        "abs_url": "https://arxiv.org/abs/2501.00001",
                        "comment": None,
                        "journal_ref": None,
                    }
                ],
            }

        async def fake_fetch_paper(arxiv_id):
            return {
                "arxiv_id": arxiv_id,
                "title": "Imported arXiv Paper",
                "authors": ["Alice", "Bob"],
                "summary": "Imported summary",
                "published": datetime(2025, 1, 1, tzinfo=timezone.utc),
                "updated": datetime(2025, 1, 2, tzinfo=timezone.utc),
                "primary_category": "cs.AI",
                "categories": ["cs.AI"],
                "doi": "10.1000/arxiv-doi",
                "pdf_url": "https://arxiv.org/pdf/2501.00001.pdf",
                "abs_url": "https://arxiv.org/abs/2501.00001",
                "comment": None,
                "journal_ref": None,
            }

        monkeypatch.setattr(literature_api, "search_papers", fake_search_papers)
        monkeypatch.setattr(literature_api, "fetch_paper", fake_fetch_paper)

        search_response = await populated_api_client.post(
            "/api/arxiv/resolve?tool_id=1",
            json={"query": "transformer retrieval"},
        )
        assert search_response.status_code == 200
        search_payload = search_response.json()
        assert search_payload["mode"] == "search"
        assert search_payload["total_results"] == 1
        assert search_payload["results"][0]["arxiv_id"] == "2501.00001"

        import_response = await populated_api_client.post(
            "/api/arxiv/resolve?tool_id=1",
            headers=user_auth_headers,
            json={"query": "arXiv:2501.00001"},
        )
        assert import_response.status_code == 200
        import_payload = import_response.json()
        assert import_payload["mode"] == "imported"
        assert import_payload["source"] == "arxiv"
        assert import_payload["reference"]["title"] == "Imported arXiv Paper"
