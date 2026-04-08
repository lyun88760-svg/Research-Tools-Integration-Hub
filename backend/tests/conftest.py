"""Shared pytest fixtures for backend tests."""

import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# Configure the test environment before importing app modules.
TEST_DB_PATH = (Path(__file__).parent / "test_app.db").resolve()
os.environ["DATABASE_URL"] = ""
os.environ["SQLite_DB_PATH"] = str(TEST_DB_PATH)
os.environ["TESTING"] = "1"
os.environ["REDIS_URL"] = "redis://localhost:6379"
os.environ["MEILISEARCH_URL"] = "http://localhost:7700"
os.environ["MEILISEARCH_API_KEY"] = ""

from app import db as db_module
from app.db import database as db_database_module
from app.db import session as db_session_module

TEST_ASYNC_DATABASE_URL = f"sqlite+aiosqlite:///{TEST_DB_PATH.as_posix()}"

test_engine = create_async_engine(
    TEST_ASYNC_DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

test_async_session_maker = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Patch the shared database objects so every module uses the same test engine.
db_module.engine = test_engine
db_module.async_session_maker = test_async_session_maker
db_database_module.engine = test_engine
db_database_module.async_session_maker = test_async_session_maker
db_database_module.DB_PATH = TEST_DB_PATH
db_database_module.DATABASE_URL = TEST_ASYNC_DATABASE_URL
db_session_module.engine = test_engine
db_session_module.async_session_maker = test_async_session_maker
db_session_module.get_database_url = lambda: TEST_ASYNC_DATABASE_URL


@pytest.fixture(autouse=True)
def reset_rate_limiter_state():
    """Reset in-memory rate limiter state so each test is isolated."""
    from app.core.rate_limit import rate_limiter

    rate_limiter.requests.clear()
    rate_limiter.bans.clear()
    yield
    rate_limiter.requests.clear()
    rate_limiter.bans.clear()


@pytest.fixture(scope="function")
async def test_db():
    """Create a fresh isolated database for each test."""
    from app.db.database import Base

    await test_engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield test_async_session_maker

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await test_engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture
async def populated_test_db(test_db):
    """Seed users, category, and tools for integration tests."""
    from app.core.security import get_password_hash
    from app.models.tool import Category, Tool, ToolTranslation
    from app.models.user import User

    async with test_async_session_maker() as db:
        db.add(
            Category(
                id=1,
                name_en="Test Category",
                name_zh="测试分类",
                slug="test-category",
                icon="test",
                sort_order=1,
            )
        )

        db.add(
            User(
                id=1,
                email="user@test.com",
                username="testuser",
                password_hash=get_password_hash("password123"),
                role="user",
            )
        )
        db.add(
            User(
                id=2,
                email="admin@test.com",
                username="admin",
                password_hash=get_password_hash("admin123"),
                role="admin",
            )
        )

        for i, status, stars in [(1, "approved", 100), (2, "approved", 200), (3, "pending", 50)]:
            tool = Tool(
                id=i,
                category_id=1,
                github_repo=f"test/tool{i}",
                official_url=f"https://tool{i}.example.com",
                license="MIT",
                programming_language="Python",
                current_version="1.0.0",
                status=status,
                github_stars=stars,
                github_forks=10 * i,
                view_count=500 * i,
                download_count=50 * i,
                created_by=1,
            )
            db.add(tool)
            await db.flush()
            db.add(
                ToolTranslation(
                    tool_id=i,
                    locale="en",
                    name=f"Tool {i}",
                    description=f"Description {i}",
                )
            )

        await db.commit()

    yield test_async_session_maker


@pytest.fixture
async def api_client(test_db):
    """Async API client backed by a fresh test database."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def populated_api_client(populated_test_db):
    """Async API client backed by seeded test data."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def user_token(populated_api_client):
    """JWT for the seeded regular user."""
    response = await populated_api_client.post(
        "/api/auth/login/json",
        json={"username": "user@test.com", "password": "password123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
async def admin_token(populated_api_client):
    """JWT for the seeded admin user."""
    response = await populated_api_client.post(
        "/api/auth/login/json",
        json={"username": "admin@test.com", "password": "admin123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
async def user_auth_headers(user_token):
    """Authorization headers for the seeded regular user."""
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
async def admin_auth_headers(admin_token):
    """Authorization headers for the seeded admin user."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def mock_redis_service():
    """Mock Redis service with async methods."""
    from app.services.redis_service import RedisService

    service = RedisService()
    mock_client = MagicMock()
    mock_client.get = AsyncMock(return_value=None)
    mock_client.set = AsyncMock(return_value=True)
    mock_client.delete = AsyncMock(return_value=1)
    mock_client.exists = AsyncMock(return_value=0)
    mock_client.expire = AsyncMock(return_value=True)
    mock_client.incr = AsyncMock(return_value=1)
    mock_client.incrby = AsyncMock(return_value=1)
    mock_client.decr = AsyncMock(return_value=0)
    mock_client.decrby = AsyncMock(return_value=0)
    mock_client.zadd = AsyncMock(return_value=1)
    mock_client.zrevrange = AsyncMock(return_value=[])
    mock_client.zrevrank = AsyncMock(return_value=None)
    mock_client.zscore = AsyncMock(return_value=None)
    mock_client.keys = AsyncMock(return_value=[])
    mock_client.ttl = AsyncMock(return_value=-1)
    mock_client.ping = AsyncMock(return_value=True)
    mock_client.close = AsyncMock(return_value=None)

    service.client = mock_client
    service._initialized = True
    service._available = True
    return service


@pytest.fixture
def mock_meilisearch_service():
    """Mock Meilisearch service."""
    from app.services.meilisearch_service import MeilisearchService

    service = MeilisearchService()
    mock_client = MagicMock()
    mock_index = MagicMock()
    mock_index.search = MagicMock(
        return_value={
            "hits": [],
            "estimatedTotalHits": 0,
            "processingTimeMs": 1,
            "query": "",
        }
    )
    mock_index.update_documents = MagicMock(return_value={"taskUid": 1})
    mock_index.delete_document = MagicMock(return_value={"taskUid": 2})
    mock_index.get_documents = MagicMock(return_value={"results": []})
    mock_index.update_searchable_attributes = MagicMock(return_value={"taskUid": 3})
    mock_index.update_sortable_attributes = MagicMock(return_value={"taskUid": 4})
    mock_index.update_filterable_attributes = MagicMock(return_value={"taskUid": 5})
    mock_index.update_displayed_attributes = MagicMock(return_value={"taskUid": 6})

    mock_client.get_index = MagicMock(return_value=mock_index)
    mock_client.create_index = MagicMock(return_value={"taskUid": 7})
    mock_client.health = MagicMock(return_value={"status": "available"})
    mock_client.get_stats = MagicMock(
        return_value={
            "databaseSize": 1000,
            "numberOfDocuments": 0,
            "numberOfIndexes": 1,
        }
    )

    service.client = mock_client
    service._initialized = True
    service._available = True
    return service


@pytest.fixture
def mock_llm_service():
    """Mock LLM service."""
    from app.services.llm_service import LLMService

    service = LLMService()
    service._initialized = True
    service.client = MagicMock()
    service.client.chat = MagicMock()
    service.client.chat.completions = MagicMock()
    service.client.chat.completions.create = AsyncMock(
        return_value=MagicMock(
            choices=[MagicMock(message=MagicMock(content="Mocked LLM response"))],
            usage=MagicMock(total_tokens=10),
        )
    )
    return service


@pytest.fixture
def mock_embedding_service():
    """Mock embedding service."""
    from app.services.embedding_service import EmbeddingService

    service = EmbeddingService()
    service._initialized = True
    service.client = MagicMock()
    service.client.embeddings = MagicMock()
    service.client.embeddings.create = AsyncMock(
        return_value=MagicMock(
            data=[MagicMock(embedding=[0.1] * 1536)],
            usage=MagicMock(total_tokens=10),
        )
    )
    return service


@pytest.fixture
def mock_redis_client():
    """Mock redis.asyncio.Redis client."""
    mock_client = MagicMock()
    mock_client.get = AsyncMock(return_value=None)
    mock_client.set = AsyncMock(return_value=True)
    mock_client.delete = AsyncMock(return_value=1)
    mock_client.exists = AsyncMock(return_value=0)
    mock_client.expire = AsyncMock(return_value=True)
    mock_client.incr = AsyncMock(return_value=1)
    mock_client.incrby = AsyncMock(return_value=1)
    mock_client.decr = AsyncMock(return_value=0)
    mock_client.decrby = AsyncMock(return_value=0)
    mock_client.zadd = AsyncMock(return_value=1)
    mock_client.zrevrange = AsyncMock(return_value=[])
    mock_client.zrevrank = AsyncMock(return_value=None)
    mock_client.zscore = AsyncMock(return_value=None)
    mock_client.keys = AsyncMock(return_value=[])
    mock_client.ttl = AsyncMock(return_value=-1)
    mock_client.ping = AsyncMock(return_value=True)
    mock_client.close = AsyncMock(return_value=None)
    mock_client.info = AsyncMock(return_value={})
    mock_client.pipeline = MagicMock(
        return_value=MagicMock(
            execute=AsyncMock(return_value=[]),
            zadd=MagicMock(return_value=MagicMock()),
            incr=MagicMock(return_value=MagicMock()),
        )
    )
    return mock_client


@pytest.fixture
def mock_meilisearch_client():
    """Mock meilisearch.Client."""
    mock_client = MagicMock()
    mock_index = MagicMock()
    mock_index.search = MagicMock(
        return_value={
            "hits": [],
            "estimatedTotalHits": 0,
            "processingTimeMs": 1,
            "query": "",
        }
    )
    mock_index.update_documents = MagicMock(return_value={"taskUid": 1})
    mock_index.delete_document = MagicMock(return_value={"taskUid": 2})
    mock_index.get_documents = MagicMock(return_value={"results": []})
    mock_index.update_searchable_attributes = MagicMock(return_value={"taskUid": 3})
    mock_index.update_sortable_attributes = MagicMock(return_value={"taskUid": 4})
    mock_index.update_filterable_attributes = MagicMock(return_value={"taskUid": 5})
    mock_index.update_displayed_attributes = MagicMock(return_value={"taskUid": 6})
    mock_index.get_document = MagicMock(return_value=None)

    mock_client.get_index = MagicMock(return_value=mock_index)
    mock_client.index = MagicMock(return_value=mock_index)
    mock_client.create_index = MagicMock(return_value={"taskUid": 7})
    mock_client.health = MagicMock(return_value={"status": "available"})
    mock_client.get_stats = MagicMock(
        return_value={
            "databaseSize": 1000,
            "numberOfDocuments": 0,
            "numberOfIndexes": 1,
        }
    )
    mock_client.delete_index = MagicMock(return_value={"taskUid": 8})
    return mock_client


@pytest.fixture
async def create_test_tool(test_db):
    """Factory fixture for creating tools quickly."""
    from sqlalchemy import select

    from app.core.security import get_password_hash
    from app.models.tool import Category, Tool, ToolTranslation
    from app.models.user import User

    async def _create_tool(db, name="Test Tool", locale="en", category_id=1, status="approved", **kwargs):
        cat_result = await db.execute(select(Category).where(Category.id == category_id))
        if not cat_result.scalar_one_or_none():
            db.add(
                Category(
                    id=category_id,
                    name_en="Test Cat",
                    name_zh="测试",
                    slug=f"cat-{category_id}",
                    icon="test",
                )
            )
            await db.flush()

        user_result = await db.execute(select(User).where(User.id == 1))
        user = user_result.scalar_one_or_none()
        if not user:
            db.add(
                User(
                    id=1,
                    email="test@test.com",
                    username="tester",
                    password_hash=get_password_hash("pass"),
                )
            )
            await db.flush()

        tool = Tool(category_id=category_id, status=status, created_by=1, **kwargs)
        db.add(tool)
        await db.flush()

        db.add(
            ToolTranslation(
                tool_id=tool.id,
                locale=locale,
                name=name,
                description=f"Description of {name}",
            )
        )
        await db.commit()
        await db.refresh(tool)
        return tool

    return _create_tool


@pytest.fixture
def tool_service(test_db):
    """Create ToolService instances backed by the test database."""
    from app.services.tools_service import ToolService

    async def _get_service(db_session=None):
        if db_session is None:
            async with test_async_session_maker() as session:
                return ToolService(db=session)
        return ToolService(db=db_session)

    return _get_service
