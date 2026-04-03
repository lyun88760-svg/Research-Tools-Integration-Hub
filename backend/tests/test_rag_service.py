"""
RAG Service 单元测试
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch


# =====================================================
# SQLiteVectorSearch 测试
# =====================================================
class TestSQLiteVectorSearch:
    """测试 SQLite 向量搜索"""

    def test_generate_key_simple(self):
        """测试简单键生成"""
        from app.services.rag_service import SQLiteVectorSearch

        vs = SQLiteVectorSearch()
        # 使用内存数据库
        vs.db_path = ":memory:"

        # 测试连接创建 (不依赖外部数据库)
        conn = vs._get_connection()
        assert conn is not None
        conn.close()

    def test_vector_search_with_mock(self):
        """测试向量搜索 (使用内存数据库模拟)"""
        from app.services.rag_service import SQLiteVectorSearch

        vs = SQLiteVectorSearch()
        vs.db_path = ":memory:"

        # Mock _get_connection to return a mock that returns empty results
        mock_conn = MagicMock()
        mock_conn.execute.return_value.fetchall.return_value = []
        vs._get_connection = MagicMock(return_value=mock_conn)

        result = vs.search(query_embedding=[0.1] * 1536, top_k=5)

        assert isinstance(result, list)


# =====================================================
# RAG Service 初始化测试
# =====================================================
class TestRAGServiceInit:
    """测试 RAG 初始化"""

    def test_rag_service_init(self):
        """测试 RAG Service 初始化"""
        from app.services.rag_service import RAGService

        service = RAGService()

        assert service.embedding_model is not None
        assert service.vector_search is not None

    def test_rag_service_has_vector_search(self):
        """测试 RAG Service 有 vector_search 属性"""
        from app.services.rag_service import RAGService

        service = RAGService()
        assert hasattr(service, 'vector_search')
        assert hasattr(service, 'embedding_model')





# =====================================================
# RAG Service 搜索结果模型测试
# =====================================================
class TestRAGServiceModels:
    """测试 RAG Service 的 Pydantic 模型"""

    def test_search_result_model(self):
        """测试 SearchResult 模型"""
        from app.services.rag_service import SearchResult

        result = SearchResult(
            tool_id=1,
            tool_name="Test Tool",
            tool_name_zh="测试工具",
            description="A test tool",
            description_zh="一个测试工具",
            category_name="Dev",
            category_name_zh="开发",
            github_repo="test/tool",
            github_stars=100,
            current_version="1.0.0",
            similarity_score=0.95,
            summary="This is a summary",
        )

        assert result.tool_id == 1
        assert result.tool_name == "Test Tool"
        assert result.similarity_score == 0.95

    def test_recommendation_request_model(self):
        """测试 RecommendationRequest 模型"""
        from app.services.rag_service import RecommendationRequest

        req = RecommendationRequest(
            query="What is a good Python tool?",
            top_k=5,
            filters={"category_id": 1},
        )

        assert req.query == "What is a good Python tool?"
        assert req.top_k == 5
        assert req.filters["category_id"] == 1

    def test_recommendation_response_model(self):
        """测试 RecommendationResponse 模型"""
        from app.services.rag_service import SearchResult, RecommendationResponse

        results = [
            SearchResult(
                tool_id=1,
                tool_name="Tool 1",
                tool_name_zh=None,
                description="Desc 1",
                description_zh=None,
                category_name="Cat",
                category_name_zh="分类",
                github_repo=None,
                github_stars=100,
                current_version="1.0",
                similarity_score=0.9,
                summary="Summary 1",
            )
        ]

        response = RecommendationResponse(
            results=results,
            query="test query",
            total=1,
        )

        assert len(response.results) == 1
        assert response.total == 1
        assert response.query == "test query"
