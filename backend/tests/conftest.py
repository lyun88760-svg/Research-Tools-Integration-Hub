"""
测试配置
提供 Mock Redis、Mock Meilisearch、测试数据库等全套 fixtures
"""

import pytest
import asyncio
import os
from unittest.mock import AsyncMock, MagicMock
from typing import AsyncGenerator

# =====================================================
# 测试环境变量 (必须在导入 app 模块之前设置)
# =====================================================
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["TESTING"] = "1"
os.environ["REDIS_URL"] = "redis://localhost:6379"
os.environ["MEILISEARCH_URL"] = "http://localhost:7700"
os.environ["MEILISEARCH_API_KEY"] = ""


# =====================================================
# SQLAlchemy 测试引擎 (内存 SQLite)
# 使用 database.py 自身的 Base 以包含所有模型
# =====================================================
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# 导入 database 模块获取 Base 和覆盖会话
# database.py 会自动导入所有 app.models.* 模块
from app import db as db_module


# 创建异步内存引擎
TEST_ASYNC_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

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


# 覆盖原模块的引擎和会话maker
db_module.engine = test_engine
db_module.async_session_maker = test_async_session_maker


# =====================================================
# 数据库初始化 fixture (每个测试前执行)
# =====================================================
@pytest.fixture(scope="function")
async def test_db():
    """
    创建测试数据库表，测试完成后清理
    每个测试函数都会获得一个全新的空数据库
    使用方式: async with test_db() as db:
    """
    from app.db.database import Base

    # 创建所有表
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield test_async_session_maker

    # 清理所有表
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# =====================================================
# Mock Redis Service Fixture
# =====================================================
@pytest.fixture
def mock_redis_service():
    """
    Mock Redis Service
    提供完整的异步 Redis 模拟，无外部依赖
    """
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


# =====================================================
# Mock Meilisearch Service Fixture
# =====================================================
@pytest.fixture
def mock_meilisearch_service():
    """
    Mock Meilisearch Service
    """
    from app.services.meilisearch_service import MeilisearchService

    service = MeilisearchService()

    mock_client = MagicMock()
    mock_index = MagicMock()
    mock_index.search = MagicMock(return_value={
        "hits": [], "estimatedTotalHits": 0, "processingTimeMs": 1, "query": "",
    })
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
    mock_client.get_stats = MagicMock(return_value={
        "databaseSize": 1000, "numberOfDocuments": 0, "numberOfIndexes": 1,
    })

    service.client = mock_client
    service._initialized = True
    service._available = True

    return service


# =====================================================
# Mock LLM Service Fixture
# =====================================================
@pytest.fixture
def mock_llm_service():
    """Mock LLM Service"""
    from app.services.llm_service import LLMService

    service = LLMService()
    service._initialized = True
    service.client = MagicMock()
    service.client.chat = MagicMock()
    service.client.chat.completions = MagicMock()
    service.client.chat.completions.create = AsyncMock(return_value=MagicMock(
        choices=[MagicMock(message=MagicMock(content="Mocked LLM response"))],
        usage=MagicMock(total_tokens=10),
    ))
    return service


# =====================================================
# Mock Embedding Service Fixture
# =====================================================
@pytest.fixture
def mock_embedding_service():
    """Mock Embedding Service"""
    from app.services.embedding_service import EmbeddingService

    service = EmbeddingService()
    service._initialized = True
    service.client = MagicMock()
    service.client.embeddings = MagicMock()
    service.client.embeddings.create = AsyncMock(return_value=MagicMock(
        data=[MagicMock(embedding=[0.1] * 1536)],
        usage=MagicMock(total_tokens=10),
    ))
    return service


# =====================================================
# 预填充数据的测试数据库 Fixture
# =====================================================
@pytest.fixture
async def populated_test_db(test_db):
    """
    预填充了示例数据的测试数据库
    """
    from app.models.tool import Tool, ToolTranslation, Category
    from app.models.user import User
    from app.core.security import get_password_hash

    async with test_async_session_maker() as db:
        category = Category(
            id=1, name_en="Test Category", name_zh="测试分类",
            slug="test-category", icon="test", sort_order=1,
        )
        db.add(category)

        user = User(
            id=1, email="user@test.com", username="testuser",
            password_hash=get_password_hash("password123"), role="user",
        )
        admin = User(
            id=2, email="admin@test.com", username="admin",
            password_hash=get_password_hash("admin123"), role="admin",
        )
        db.add(user)
        db.add(admin)

        for i, status, stars in [(1, "approved", 100), (2, "approved", 200), (3, "pending", 50)]:
            tool = Tool(
                id=i, category_id=1, github_repo=f"test/tool{i}",
                official_url=f"https://tool{i}.example.com",
                license="MIT", programming_language="Python",
                current_version="1.0.0", status=status,
                github_stars=stars, github_forks=10 * i,
                view_count=500 * i, download_count=50 * i, created_by=1,
            )
            db.add(tool)
            await db.flush()

            db.add(ToolTranslation(
                tool_id=i, locale="en",
                name=f"Tool {i}", description=f"Description {i}",
            ))

        await db.commit()

    yield test_async_session_maker


# =====================================================
# Mock Redis 客户端 Patch Fixture
# =====================================================
@pytest.fixture
def mock_redis_client():
    """Mock redis.asyncio.Redis 客户端"""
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
    mock_client.pipeline = MagicMock(return_value=MagicMock(
        execute=AsyncMock(return_value=[]),
        zadd=MagicMock(return_value=MagicMock()),
        incr=MagicMock(return_value=MagicMock()),
    ))
    return mock_client


# =====================================================
# Mock Meilisearch 客户端 Patch Fixture
# =====================================================
@pytest.fixture
def mock_meilisearch_client():
    """Mock meilisearch.Client"""
    mock_client = MagicMock()
    mock_index = MagicMock()
    mock_index.search = MagicMock(return_value={
        "hits": [], "estimatedTotalHits": 0, "processingTimeMs": 1, "query": "",
    })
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
    mock_client.get_stats = MagicMock(return_value={
        "databaseSize": 1000, "numberOfDocuments": 0, "numberOfIndexes": 1,
    })
    mock_client.delete_index = MagicMock(return_value={"taskUid": 8})

    return mock_client


# =====================================================
# 快速工具创建 Fixture
# =====================================================
@pytest.fixture
async def create_test_tool(test_db):
    """工厂 fixture: 快速创建测试工具"""
    from app.models.tool import Tool, ToolTranslation, Category
    from app.models.user import User
    from app.core.security import get_password_hash
    from sqlalchemy import select

    async def _create_tool(db, name="Test Tool", locale="en", category_id=1, status="approved", **kwargs):
        cat_result = await db.execute(select(Category).where(Category.id == category_id))
        if not cat_result.scalar_one_or_none():
            cat = Category(id=category_id, name_en="Test Cat", name_zh="测试", slug=f"cat-{category_id}", icon="test")
            db.add(cat)
            await db.flush()

        user_result = await db.execute(select(User).where(User.id == 1))
        user = user_result.scalar_one_or_none()
        if not user:
            user = User(id=1, email="test@test.com", username="tester", password_hash=get_password_hash("pass"))
            db.add(user)
            await db.flush()

        tool = Tool(category_id=category_id, status=status, created_by=1, **kwargs)
        db.add(tool)
        await db.flush()

        trans = ToolTranslation(
            tool_id=tool.id, locale=locale, name=name, description=f"Description of {name}",
        )
        db.add(trans)
        await db.commit()
        await db.refresh(tool)
        return tool

    return _create_tool


# =====================================================
# 工具服务测试 Fixture
# =====================================================
@pytest.fixture
def tool_service(test_db):
    """创建 ToolService 实例"""
    from app.services.tools_service import ToolService

    async def _get_service(db_session=None):
        if db_session is None:
            async with test_async_session_maker() as session:
                return ToolService(db=session)
        return ToolService(db=db_session)

    return _get_service
