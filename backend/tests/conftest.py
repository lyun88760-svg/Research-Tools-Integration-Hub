"""
测试配置
"""

import pytest


# 异步测试配置
def pytest_configure(config):
    """Pytest配置"""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )


# 测试夹具
@pytest.fixture
def sample_tool_data():
    """示例工具数据"""
    return {
        "category_id": 1,
        "github_repo": "test/test",
        "official_url": "https://example.com",
        "license": "MIT",
        "programming_language": "Python",
        "current_version": "1.0.0",
        "status": "approved",
        "translations": [
            {
                "locale": "en",
                "name": "Test Tool",
                "description": "A test tool",
                "tags": ["test", "example"]
            },
            {
                "locale": "zh",
                "name": "测试工具",
                "description": "一个测试工具",
                "tags": ["测试", "示例"]
            }
        ]
    }


@pytest.fixture
def sample_category_data():
    """示例分类数据"""
    return {
        "name_en": "Test Category",
        "name_zh": "测试分类",
        "slug": "test-category",
        "icon": "test-icon"
    }


@pytest.fixture
def sample_user_data():
    """示例用户数据"""
    return {
        "email": "test@example.com",
        "username": "testuser",
        "password": "testpass123",
        "role": "user"
    }
