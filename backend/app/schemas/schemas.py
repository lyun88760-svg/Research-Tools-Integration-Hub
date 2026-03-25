"""
Pydantic Schemas
请求和响应模型定义
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime


# =====================================================
# 用户 Schemas
# =====================================================
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100)


class UserResponse(UserBase):
    id: int
    role: str
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    username: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# =====================================================
# 分类 Schemas
# =====================================================
class CategoryResponse(BaseModel):
    id: int
    parent_id: Optional[int] = None
    name_en: str
    name_zh: str
    slug: str
    icon: Optional[str] = None
    sort_order: int

    class Config:
        from_attributes = True


# =====================================================
# 工具翻译 Schemas
# =====================================================
class ToolTranslationBase(BaseModel):
    locale: str = Field(..., pattern="^(en|zh|ja|ko)$")
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    tutorial_markdown: Optional[str] = None
    installation_guide: Optional[str] = None
    tags: Optional[str] = None  # JSON string


class ToolTranslationCreate(ToolTranslationBase):
    pass


class ToolTranslationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tutorial_markdown: Optional[str] = None
    installation_guide: Optional[str] = None
    tags: Optional[str] = None


class ToolTranslationResponse(ToolTranslationBase):
    id: int
    tool_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# =====================================================
# 工具 Schemas
# =====================================================
class ToolBase(BaseModel):
    category_id: Optional[int] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    download_url: Optional[str] = None
    logo_url: Optional[str] = None
    programming_language: Optional[str] = None
    license: Optional[str] = None


class ToolCreate(ToolBase):
    """创建工具请求"""
    translations: List[ToolTranslationCreate] = Field(..., min_length=1)
    is_featured: bool = False
    status: str = "pending"


class ToolUpdate(BaseModel):
    """更新工具请求"""
    category_id: Optional[int] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    download_url: Optional[str] = None
    logo_url: Optional[str] = None
    programming_language: Optional[str] = None
    license: Optional[str] = None
    current_version: Optional[str] = None
    is_featured: Optional[bool] = None
    is_verified: Optional[bool] = None
    status: Optional[str] = None
    translations: Optional[List[ToolTranslationUpdate]] = None


class ToolMetadataResponse(BaseModel):
    """工具元数据响应"""
    id: int
    category_id: Optional[int]
    github_repo: Optional[str]
    official_url: Optional[str]
    download_url: Optional[str]
    logo_url: Optional[str]
    programming_language: Optional[str]
    license: Optional[str]
    current_version: Optional[str]

    # CSDN 教程链接
    csdn_install_url: Optional[str] = None
    csdn_usage_url: Optional[str] = None
    csdn_install_title: Optional[str] = None
    csdn_usage_title: Optional[str] = None

    github_stars: int
    github_forks: int
    github_watchers: int
    download_count: int
    view_count: int
    rating_count: int
    rating_sum: int

    is_featured: bool
    is_verified: bool
    status: str

    created_by: Optional[int]
    approved_by: Optional[int]
    created_at: datetime
    updated_at: datetime

    rating_avg: float = 0.0

    class Config:
        from_attributes = True


class ToolListItem(BaseModel):
    """工具列表项 (含翻译)"""
    id: int
    category_id: Optional[int]
    github_repo: Optional[str]
    official_url: Optional[str] = None
    logo_url: Optional[str]
    programming_language: Optional[str]
    current_version: Optional[str]
    github_stars: int
    github_forks: int
    view_count: int
    rating_count: int
    rating_sum: int
    is_featured: bool
    is_verified: bool
    status: str
    created_at: datetime
    updated_at: datetime

    # 翻译字段
    name: str
    description: Optional[str]
    tags: Optional[str]

    rating_avg: float = 0.0

    class Config:
        from_attributes = True


class ToolDetailResponse(ToolMetadataResponse):
    """工具详情响应 (含所有翻译)"""
    translations: List[ToolTranslationResponse] = []

    # 别名翻译
    name_en: Optional[str] = None
    name_zh: Optional[str] = None
    description_en: Optional[str] = None
    description_zh: Optional[str] = None
    tutorial_markdown_en: Optional[str] = None
    tutorial_markdown_zh: Optional[str] = None
    tags_en: Optional[str] = None
    tags_zh: Optional[str] = None

    class Config:
        from_attributes = True


# =====================================================
# 搜索 Schemas
# =====================================================
class SearchQuery(BaseModel):
    query: str
    top_k: int = 5
    category_id: Optional[int] = None


class SearchResult(BaseModel):
    """搜索结果项"""
    tool_id: int
    tool_name: str
    tool_name_zh: Optional[str]
    description: str
    description_zh: Optional[str]
    category_name: str
    category_name_zh: str
    github_repo: Optional[str]
    github_stars: int
    current_version: Optional[str]
    similarity_score: float
    summary: str


class SearchResponse(BaseModel):
    """搜索响应"""
    results: List[SearchResult]
    query: str
    total: int
    explanation: Optional[str] = None


# =====================================================
# 工具列表查询参数
# =====================================================
class ToolListParams(BaseModel):
    """工具列表查询参数"""
    category: Optional[str] = None
    category_id: Optional[int] = None
    sort: str = "created_at"
    order: str = "desc"
    page: int = 1
    limit: int = 20
    status: str = "approved"


class ToolListResponse(BaseModel):
    """工具列表响应"""
    tools: List[ToolListItem]
    total: int
    page: int
    limit: int
    pages: int
