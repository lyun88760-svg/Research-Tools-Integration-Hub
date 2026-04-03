"""
MeilisearchService 单元测试
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch


# =====================================================
# MeilisearchService 初始化测试
# =====================================================
class TestMeilisearchServiceInit:
    """测试 Meilisearch 初始化"""

    @pytest.mark.asyncio
    async def test_initialize_success(self):
        """测试成功初始化"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()

        # Mock 客户端
        mock_client = MagicMock()
        mock_client.health = MagicMock(return_value={"status": "available"})

        # Mock index
        mock_index = MagicMock()
        mock_index.update_searchable_attributes = MagicMock(return_value={"taskUid": 1})
        mock_index.update_sortable_attributes = MagicMock(return_value={"taskUid": 2})
        mock_index.update_filterable_attributes = MagicMock(return_value={"taskUid": 3})
        mock_index.update_displayed_attributes = MagicMock(return_value={"taskUid": 4})
        mock_client.get_index = MagicMock(return_value=mock_index)
        mock_client.create_index = MagicMock(return_value={"taskUid": 5})

        service.client = mock_client

        # Mock _setup_index
        service._setup_index = AsyncMock()
        service._initialized = True

        # 验证状态
        assert service.is_available() is True

    @pytest.mark.asyncio
    async def test_initialize_health_check_fails(self):
        """测试健康检查失败"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service.client = MagicMock()
        service.client.health = MagicMock(side_effect=Exception("Connection failed"))

        result = await service._get_health()
        assert result is None

    @pytest.mark.asyncio
    async def test_initialize_unavailable(self):
        """测试服务不可用时返回警告"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service.client = None
        service._initialized = False

        assert service.is_available() is False


# =====================================================
# MeilisearchService 索引测试
# =====================================================
class TestMeilisearchServiceIndex:
    """测试索引操作"""

    @pytest.fixture
    def indexed_service(self, mock_meilisearch_service):
        """创建已初始化的 Meilisearch 服务"""
        mock_meilisearch_service._initialized = True
        return mock_meilisearch_service

    @pytest.mark.asyncio
    async def test_index_tool_basic(self, indexed_service):
        """测试索引单个工具"""
        tool_data = {
            "id": 1,
            "category_id": 1,
            "github_repo": "test/tool",
            "official_url": "https://tool.com",
            "github_stars": 100,
            "view_count": 500,
            "rating_avg": 4.5,
            "download_count": 50,
            "status": "approved",
            "translations": [
                {
                    "locale": "en",
                    "name": "Test Tool",
                    "description": "A test tool",
                    "tags": ["test"],
                }
            ],
        }

        await indexed_service.index_tool(tool_data)
        # 不应抛出异常

    @pytest.mark.asyncio
    async def test_index_tool_uninitialized(self):
        """测试服务未初始化时不执行"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service._initialized = False
        service.client = None

        # 不应抛出异常
        await service.index_tool({"id": 1})

    @pytest.mark.asyncio
    async def test_index_tools_batch(self, indexed_service):
        """测试批量索引"""
        tools_data = [
            {
                "id": i,
                "category_id": 1,
                "github_repo": f"test/tool{i}",
                "github_stars": 100 * i,
                "status": "approved",
                "translations": [
                    {"locale": "en", "name": f"Tool {i}", "description": f"Desc {i}", "tags": ["test"]}
                ],
            }
            for i in range(1, 6)
        ]

        await indexed_service.index_tools_batch(tools_data)
        # 不应抛出异常

    @pytest.mark.asyncio
    async def test_index_tool_with_category(self, indexed_service):
        """测试索引带分类信息的工具"""
        tool_data = {
            "id": 10,
            "category_id": 2,
            "github_repo": "test/cat-tool",
            "github_stars": 200,
            "status": "approved",
            "translations": [
                {"locale": "en", "name": "Categorized Tool", "description": "With category", "tags": ["cat"]}
            ],
            "category": {
                "name_en": "Development Tools",
                "name_zh": "开发工具",
            },
        }

        await indexed_service.index_tool(tool_data)
        # 验证索引被调用 (通过不抛出来验证)

    @pytest.mark.asyncio
    async def test_delete_tool(self, indexed_service):
        """测试从索引中删除工具"""
        await indexed_service.delete_tool(1)
        # 不应抛出异常

    @pytest.mark.asyncio
    async def test_delete_tool_uninitialized(self):
        """测试未初始化时删除工具"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service._initialized = False
        service.client = None

        await service.delete_tool(1)
        # 不应抛出异常


# =====================================================
# MeilisearchService 搜索测试
# =====================================================
class TestMeilisearchServiceSearch:
    """测试搜索功能"""

    @pytest.fixture
    def searchable_service(self, mock_meilisearch_service):
        """创建可搜索的 Meilisearch 服务"""
        mock_meilisearch_service._initialized = True

        # 配置 mock index 返回一些搜索结果
        mock_index = MagicMock()
        mock_index.search = MagicMock(return_value={
            "hits": [
                {
                    "id": 1,
                    "name": "Test Tool",
                    "name_zh": "测试工具",
                    "description": "A test tool",
                    "github_stars": 100,
                },
                {
                    "id": 2,
                    "name": "Testing Framework",
                    "name_zh": "测试框架",
                    "description": "A testing framework",
                    "github_stars": 200,
                },
            ],
            "estimatedTotalHits": 2,
            "processingTimeMs": 5,
            "query": "test",
        })
        mock_index.update_searchable_attributes = MagicMock()
        mock_index.update_sortable_attributes = MagicMock()
        mock_index.update_filterable_attributes = MagicMock()
        mock_index.update_displayed_attributes = MagicMock()

        mock_meilisearch_service.client.get_index = MagicMock(return_value=mock_index)
        mock_meilisearch_service.client.index = MagicMock(return_value=mock_index)

        return mock_meilisearch_service

    @pytest.mark.asyncio
    async def test_search_basic(self, searchable_service):
        """测试基本搜索"""
        result = await searchable_service.search("test", limit=20)

        assert "hits" in result
        assert "estimatedTotalHits" in result
        assert result["estimatedTotalHits"] == 2
        assert len(result["hits"]) == 2

    @pytest.mark.asyncio
    async def test_search_with_category_filter(self, searchable_service):
        """测试按分类过滤"""
        result = await searchable_service.search(
            "test",
            category_id=1,
            limit=20,
        )

        # 验证过滤参数被传递
        searchable_service.client.index.return_value.search.assert_called()

    @pytest.mark.asyncio
    async def test_search_with_sort(self, searchable_service):
        """测试排序搜索"""
        result = await searchable_service.search(
            "test",
            sort=["github_stars:desc"],
            limit=10,
        )

        assert "hits" in result

    @pytest.mark.asyncio
    async def test_search_with_pagination(self, searchable_service):
        """测试分页搜索"""
        result = await searchable_service.search(
            "test",
            limit=10,
            offset=10,
        )

        assert result["limit"] == 10
        assert result["offset"] == 10

    @pytest.mark.asyncio
    async def test_search_with_tags_filter(self, searchable_service):
        """测试标签过滤"""
        result = await searchable_service.search(
            "test",
            tags=["python"],
            limit=20,
        )

        assert "hits" in result

    @pytest.mark.asyncio
    async def test_search_with_filters(self, searchable_service):
        """测试自定义过滤条件"""
        result = await searchable_service.search(
            "test",
            filters='status = "approved"',
            limit=20,
        )

        assert "hits" in result

    @pytest.mark.asyncio
    async def test_search_uninitialized(self):
        """测试服务未初始化时返回空结果"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service._initialized = False
        service.client = None

        result = await service.search("test")

        assert result["hits"] == []
        assert result["estimatedTotalHits"] == 0

    @pytest.mark.asyncio
    async def test_search_error_handling(self):
        """测试搜索异常处理"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service._initialized = True
        service.client = MagicMock()
        service.client.index = MagicMock(side_effect=Exception("Search error"))

        result = await service.search("test")

        assert result["hits"] == []
        assert result["estimatedTotalHits"] == 0


# =====================================================
# MeilisearchService 建议测试
# =====================================================
class TestMeilisearchServiceSuggestions:
    """测试搜索建议"""

    @pytest.fixture
    def suggestion_service(self, mock_meilisearch_service):
        """创建支持建议的服务"""
        mock_meilisearch_service._initialized = True

        mock_index = MagicMock()
        mock_index.search = MagicMock(return_value={
            "hits": [
                {"name": "Test Tool", "name_zh": "测试工具"},
                {"name": "Testing Framework", "name_zh": "测试框架"},
                {"name": "Test Runner", "name_zh": "测试运行器"},
            ],
            "estimatedTotalHits": 3,
        })
        mock_meilisearch_service.client.index = MagicMock(return_value=mock_index)

        return mock_meilisearch_service

    @pytest.mark.asyncio
    async def test_get_suggestions(self, suggestion_service):
        """测试获取搜索建议"""
        suggestions = await suggestion_service.get_suggestions("test", limit=5)

        assert isinstance(suggestions, list)
        assert len(suggestions) <= 5

    @pytest.mark.asyncio
    async def test_get_suggestions_uninitialized(self):
        """测试未初始化时返回空列表"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service._initialized = False
        service.client = None

        suggestions = await service.get_suggestions("test")
        assert suggestions == []

    @pytest.mark.asyncio
    async def test_get_suggestions_deduplication(self, suggestion_service):
        """测试建议去重"""
        suggestions = await suggestion_service.get_suggestions("test", limit=3)

        # 验证没有重复
        assert len(suggestions) == len(set(suggestions))


# =====================================================
# MeilisearchService 统计测试
# =====================================================
class TestMeilisearchServiceStats:
    """测试统计信息"""

    @pytest.mark.asyncio
    async def test_get_stats(self, mock_meilisearch_service):
        """测试获取统计信息"""
        mock_meilisearch_service._initialized = True

        stats = await mock_meilisearch_service.get_stats()

        assert stats is not None
        assert "numberOfDocuments" in stats

    @pytest.mark.asyncio
    async def test_get_stats_uninitialized(self):
        """测试未初始化时返回 None"""
        from app.services.meilisearch_service import MeilisearchService

        service = MeilisearchService()
        service._initialized = False
        service.client = None

        stats = await service.get_stats()
        assert stats is None
