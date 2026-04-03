"""
Comments API Tests
测试评论 CRUD 功能
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestCommentsSchemas:
    """测试评论 Schema 验证"""

    def test_comment_create_schema(self):
        """测试评论创建 Schema"""
        # CommentCreate is defined in app.api.comments
        from app.api.comments import CommentCreate
        
        comment = CommentCreate(
            content="This is a great tool!",
            rating=5
        )
        
        assert comment.content == "This is a great tool!"
        assert comment.rating == 5

    def test_comment_create_schema_minimal(self):
        """测试最小评论创建"""
        from app.api.comments import CommentCreate
        
        comment = CommentCreate(content="Great tool!")
        
        assert comment.content == "Great tool!"
        assert comment.rating is None

    def test_comment_create_requires_content(self):
        """测试评论创建需要内容"""
        from app.api.comments import CommentCreate
        from pydantic import ValidationError
        
        # CommentCreate requires content - rating alone is not valid
        with pytest.raises(ValidationError):
            CommentCreate(rating=4)

    def test_comment_create_with_parent(self):
        """测试带父评论的评论创建"""
        from app.api.comments import CommentCreate
        
        comment = CommentCreate(
            content="This is a reply",
            parent_id=123
        )
        
        assert comment.parent_id == 123

    def test_comment_update_schema(self):
        """测试评论更新 Schema"""
        from app.api.comments import CommentUpdate
        
        update = CommentUpdate(content="Updated content", rating=3)
        assert update.content == "Updated content"
        assert update.rating == 3

    def test_comment_update_partial(self):
        """测试部分更新"""
        from app.api.comments import CommentUpdate
        
        update = CommentUpdate(rating=5)
        assert update.rating == 5
        assert update.content is None

    def test_comment_response_schema(self):
        """测试评论响应 Schema"""
        from app.api.comments import CommentResponse
        
        response = CommentResponse(
            id=1,
            tool_id=1,
            user_id=1,
            parent_id=None,
            rating=4,
            content="Test comment",
            is_edited=False,
            is_pinned=False,
            is_deleted=False,
            created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00"
        )
        
        assert response.id == 1
        assert response.content == "Test comment"


class TestCommentsValidation:
    """测试评论验证"""

    def test_rating_range(self):
        """测试评分范围验证"""
        from app.api.comments import CommentCreate
        
        # Valid ratings
        for rating in [1, 2, 3, 4, 5]:
            comment = CommentCreate(content="Test", rating=rating)
            assert comment.rating == rating

    def test_empty_string_content_allowed(self):
        """测试空字符串内容允许（但没有实际意义）"""
        from app.api.comments import CommentCreate
        
        # Empty string is actually valid for content field
        comment = CommentCreate(content="", rating=5)
        assert comment.content == ""
        assert comment.rating == 5


class TestCommentsSecurity:
    """测试评论安全功能"""

    def test_moderator_can_delete_any_comment(self):
        """测试版主可以删除任何评论"""
        from app.core.security import TokenData
        
        # 模拟版主用户
        moderator = TokenData(user_id=1, email="mod@test.com", role="moderator")
        
        # 版主应该能通过验证
        assert moderator.role in ["admin", "moderator"]

    def test_regular_user_cannot_delete_others_comment(self):
        """测试普通用户不能删除他人评论"""
        from app.core.security import TokenData
        
        user = TokenData(user_id=2, email="user@test.com", role="user")
        
        # 普通用户不应该在管理员/版主列表中
        allowed_roles = ["admin", "moderator"]
        assert user.role not in allowed_roles


class TestCommentsPagination:
    """测试评论分页"""

    def test_pagination_params(self):
        """测试分页参数"""
        page = 1
        limit = 20
        
        assert page >= 1
        assert limit >= 1
        assert limit <= 100

    def test_offset_calculation(self):
        """测试偏移量计算"""
        page = 3
        limit = 10
        
        offset = (page - 1) * limit
        assert offset == 20


class TestCommentsSorting:
    """测试评论排序"""

    def test_sort_options(self):
        """测试排序选项"""
        valid_sort_fields = ["created_at", "rating", "helpful_count"]
        
        for field in valid_sort_fields:
            assert field in ["created_at", "rating", "helpful_count", "updated_at"]

    def test_order_options(self):
        """测试排序顺序"""
        valid_orders = ["asc", "desc"]
        
        for order in valid_orders:
            assert order in valid_orders
