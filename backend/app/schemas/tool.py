"""
工具相关的 Pydantic Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# =====================================================
# 翻译 Schema
# =====================================================
class ToolTranslationBase(BaseModel):
    """翻译基础字段"""
    locale: str = Field(..., pattern="^(en|zh|ja|ko)$")
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    tutorial_markdown: Optional[str] = None
    installation_guide: Optional[str] = None
    tags: Optional[List[str]] = None


class ToolTranslationCreate(ToolTranslationBase):
    """创建翻译"""
    pass


class ToolTranslationUpdate(BaseModel):
    """更新翻译"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    tutorial_markdown: Optional[str] = None
    installation_guide: Optional[str] = None
    tags: Optional[List[str]] = None


class ToolTranslationResponse(ToolTranslationBase):
    """翻译响应"""
    id: int
    tool_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# =====================================================
# 工具基础 Schema (元数据)
# =====================================================
class ToolBase(BaseModel):
    """工具基础字段"""
    category_id: Optional[int] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    logo_url: Optional[str] = None
    license: Optional[str] = None
    programming_language: Optional[str] = None


class ToolCreate(ToolBase):
    """创建工具请求 (管理员)"""
    # 元数据
    category_id: Optional[int] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    download_url: Optional[str] = None
    logo_url: Optional[str] = None
    license: Optional[str] = None
    programming_language: Optional[str] = None
    is_featured: bool = False
    status: str = "pending"

    # 翻译 (支持多语言)
    translations: List[ToolTranslationCreate] = Field(
        ...,
        min_length=1,
        description="至少需要一种语言版本"
    )


class ToolUpdate(BaseModel):
    """更新工具请求"""
    category_id: Optional[int] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    download_url: Optional[str] = None
    logo_url: Optional[str] = None
    license: Optional[str] = None
    programming_language: Optional[str] = None
    current_version: Optional[str] = None
    is_featured: Optional[bool] = None
    is_verified: Optional[bool] = None
    status: Optional[str] = None

    # 翻译更新
    translations: Optional[List[ToolTranslationUpdate]] = None


# =====================================================
# 工具响应 Schema
# =====================================================
class ToolMetadataResponse(BaseModel):
    """工具元数据响应"""
    id: int
    category_id: Optional[int]
    github_repo: Optional[str]
    official_url: Optional[str]
    download_url: Optional[str]
    logo_url: Optional[str]
    license: Optional[str]
    programming_language: Optional[str]
    current_version: Optional[str]
    platforms: Optional[str] = None
    architectures: Optional[str] = None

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

    # 计算属性
    @property
    def rating_avg(self) -> float:
        if self.rating_count == 0:
            return 0.0
        return round(self.rating_sum / self.rating_count, 2)

    class Config:
        from_attributes = True


class ToolListItem(BaseModel):
    """工具列表项 (包含翻译)"""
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

    # 翻译字段 (根据 Accept-Language 返回)
    name: str
    name_zh: Optional[str] = None
    name_en: Optional[str] = None
    description: Optional[str]
    description_zh: Optional[str] = None
    description_en: Optional[str] = None
    tags: Optional[List[str]]

    @property
    def rating_avg(self) -> float:
        if self.rating_count == 0:
            return 0.0
        return round(self.rating_sum / self.rating_count, 2)

    class Config:
        from_attributes = True


class ToolDetailResponse(ToolMetadataResponse):
    """工具详情响应 (包含所有翻译)"""
    translations: List[ToolTranslationResponse] = []

    # 别名翻译
    name_zh: Optional[str] = None
    name_en: Optional[str] = None
    description_zh: Optional[str] = None
    description_en: Optional[str] = None
    tutorial_markdown_zh: Optional[str] = None
    tutorial_markdown_en: Optional[str] = None
    installation_guide_zh: Optional[str] = None
    installation_guide_en: Optional[str] = None
    tags_zh: Optional[List[str]] = None
    tags_en: Optional[List[str]] = None

    class Config:
        from_attributes = True


# =====================================================
# 查询参数 Schema
# =====================================================
class ToolListParams(BaseModel):
    """工具列表查询参数"""
    category: Optional[str] = None
    category_id: Optional[int] = None
    sort: str = "created_at"  # created_at, updated_at, clicks, rating_avg, stars
    order: str = "desc"  # asc, desc
    page: int = 1
    limit: int = 20
    status: str = "approved"  # approved, pending, rejected, all


class ToolListResponse(BaseModel):
    """工具列表响应"""
    tools: List[ToolListItem]
    total: int
    page: int
    limit: int
    pages: int


# =====================================================
# 排序选项
# =====================================================
class SortOption:
    """排序选项"""
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    CLICKS = "view_count"
    RATING_AVG = "rating_avg"
    STARS = "github_stars"

    @classmethod
    def get_valid_sorts(cls) -> List[str]:
        return [cls.CREATED_AT, cls.UPDATED_AT, cls.CLICKS, cls.RATING_AVG, cls.STARS]
