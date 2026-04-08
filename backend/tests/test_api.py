"""
API 单元测试
测试主要的API端点
"""

import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.usefixtures("populated_test_db")


class TestHealthCheck:
    """健康检查测试"""

    @pytest.mark.asyncio
    async def test_root_endpoint(self):
        """测试根端点"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/")
            assert response.status_code == 200
            data = response.json()
            assert "name" in data
            assert "version" in data
            assert data["status"] == "running"

    @pytest.mark.asyncio
    async def test_health_endpoint(self):
        """测试健康检查端点"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"


class TestToolsAPI:
    """工具API测试"""

    @pytest.mark.asyncio
    async def test_list_tools(self):
        """测试获取工具列表"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/tools")
            assert response.status_code == 200
            data = response.json()
            assert "tools" in data
            assert "total" in data
            assert isinstance(data["tools"], list)

    @pytest.mark.asyncio
    async def test_list_tools_with_pagination(self):
        """测试分页"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/tools?page=1&limit=10")
            assert response.status_code == 200
            data = response.json()
            assert len(data["tools"]) <= 10

    @pytest.mark.asyncio
    async def test_list_tools_with_sort(self):
        """测试排序"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/tools?sort=github_stars&order=desc")
            assert response.status_code == 200
            data = response.json()
            assert "tools" in data

    @pytest.mark.asyncio
    async def test_list_tools_with_search(self):
        """测试搜索"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/tools?q=test")
            assert response.status_code == 200
            data = response.json()
            assert "tools" in data

    @pytest.mark.asyncio
    async def test_get_tool_detail(self):
        """测试获取工具详情"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 先获取一个有效的tool_id
            list_response = await client.get("/api/tools?limit=1")
            if list_response.status_code == 200 and list_response.json()["tools"]:
                tool_id = list_response.json()["tools"][0]["id"]
                response = await client.get(f"/api/tools/{tool_id}")
                assert response.status_code == 200
                data = response.json()
                assert data["id"] == tool_id


class TestCategoriesAPI:
    """分类API测试"""

    @pytest.mark.asyncio
    async def test_get_categories(self):
        """测试获取所有分类"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/tools/categories/all")
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)


class TestRankingAPI:
    """排行榜API测试"""

    @pytest.mark.asyncio
    async def test_stars_ranking(self):
        """测试Stars排行榜"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/ranking/stars")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert "ranking_type" in data
            assert data["ranking_type"] == "stars"
            assert isinstance(data["items"], list)

    @pytest.mark.asyncio
    async def test_rating_ranking(self):
        """测试评分排行榜"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/ranking/rating")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert data["ranking_type"] == "rating"

    @pytest.mark.asyncio
    async def test_downloads_ranking(self):
        """测试下载量排行榜"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/ranking/downloads")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert data["ranking_type"] == "downloads"

    @pytest.mark.asyncio
    async def test_views_ranking(self):
        """测试浏览量排行榜"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/ranking/views")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert data["ranking_type"] == "views"

    @pytest.mark.asyncio
    async def test_hot_ranking(self):
        """测试热门排行榜"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/ranking/hot?days=7")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data

    @pytest.mark.asyncio
    async def test_comprehensive_ranking(self):
        """测试综合排行榜"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/ranking/comprehensive")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert data["ranking_type"] == "comprehensive"


class TestRAGAPI:
    """RAG API测试"""

    @pytest.mark.asyncio
    async def test_rag_health(self):
        """测试RAG健康检查"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/rag/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data

    @pytest.mark.asyncio
    async def test_search_suggestions(self):
        """测试搜索建议"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/rag/suggestions?q=test")
            assert response.status_code == 200
            data = response.json()
            assert "suggestions" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
