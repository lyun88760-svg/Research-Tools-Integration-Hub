"""
工具管理 API (管理员接口)
完整的数据库 CRUD 操作
"""
import asyncio
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional, List

from app.db.database import async_session_maker
from app.crud.crud import ToolCRUD, DuplicateToolError
from app.core.security import TokenData, get_current_user
from app.api.dependencies import AdminGuard
from app.models.user import User

router = APIRouter(prefix="/api/admin/tools", tags=["Admin - Tools Management"])


# =====================================================
# Schemas (从 schemas.py 导入)
# =====================================================
from app.schemas.schemas import (
    ToolTranslationCreate,
    ToolTranslationUpdate,
    ToolCreate,
    ToolUpdate,
)

# 本地响应 Schema
class ToolResponse(BaseModel):
    """工具响应"""
    id: int
    category_id: Optional[int]
    github_repo: Optional[str]
    official_url: Optional[str]
    download_url: Optional[str]
    logo_url: Optional[str]
    programming_language: Optional[str]
    license: Optional[str]
    is_featured: bool
    is_verified: bool
    status: str
    created_by: Optional[int]

    class Config:
        from_attributes = True


class ToolListResponse(BaseModel):
    """工具列表响应"""
    tools: List[ToolResponse]
    total: int
    page: int
    limit: int
    pages: int


# =====================================================
# 辅助函数
# =====================================================
def tool_to_response(tool) -> ToolResponse:
    """将 Tool 对象转换为 ToolResponse"""
    return ToolResponse(
        id=tool.id,
        category_id=tool.category_id,
        github_repo=tool.github_repo,
        official_url=tool.official_url,
        download_url=tool.download_url,
        logo_url=tool.logo_url,
        programming_language=tool.programming_language,
        license=tool.license,
        is_featured=tool.is_featured,
        is_verified=tool.is_verified,
        status=tool.status,
        created_by=tool.created_by
    )


# =====================================================
# 工具 CRUD 接口 (需要管理员权限)
# =====================================================
@router.post("/", response_model=ToolResponse, status_code=status.HTTP_201_CREATED)
async def create_tool(
    tool_data: ToolCreate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    创建新工具 (仅管理员)

    需要 Admin 角色
    """
    # 验证官网链接必填
    if not tool_data.official_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="官网链接 (official_url) 为必填项"
        )

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        try:
            tool = await crud.create(tool_data, current_user.user_id)
            return tool_to_response(tool)
        except DuplicateToolError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc)
            ) from exc


@router.get("/", response_model=ToolListResponse)
async def list_all_tools(
    current_user: TokenData = Depends(AdminGuard),
    page: int = 1,
    limit: int = 20,
    status: Optional[str] = None
):
    """
    获取所有工具 (仅管理员)
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tools, total = await crud.list_tools(
            locale="en",
            page=page,
            limit=limit,
            status=status or "all"
        )

        return ToolListResponse(
            tools=[tool_to_response(t) for t in tools],
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit
        )


@router.get("/{tool_id:int}", response_model=ToolResponse)
async def get_tool(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取工具详情 (仅管理员)
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.get_by_id(tool_id)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        return tool_to_response(tool)


@router.put("/{tool_id:int}", response_model=ToolResponse)
async def update_tool(
    tool_id: int,
    tool_data: ToolUpdate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    更新工具 (仅管理员)
    """
    # 检查是否试图清除官网链接
    if tool_data.official_url is not None and not tool_data.official_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="官网链接 (official_url) 不能为空"
        )

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.update(tool_id, tool_data)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        return tool_to_response(tool)


@router.delete("/{tool_id:int}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tool(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    删除工具 (仅管理员)

    彻底删除工具及其所有翻译、评论
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)

        # 删除向量索引
        from app.crud.crud import VectorSearch
        vector_search = VectorSearch()
        vector_search.delete_embedding(tool_id)

        success = await crud.delete(tool_id)

        if not success:
            raise HTTPException(status_code=404, detail="Tool not found")

        return None


@router.patch("/{tool_id:int}/approve", response_model=ToolResponse)
async def approve_tool(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    审核通过工具 (仅管理员)
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool_update = ToolUpdate(
            status="approved",
            is_verified=True,
            approved_by=current_user.user_id
        )
        tool = await crud.update(tool_id, tool_update)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        return tool_to_response(tool)


@router.patch("/{tool_id:int}/reject", response_model=ToolResponse)
async def reject_tool(
    tool_id: int,
    reason: Optional[str] = None,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    拒绝工具 (仅管理员)
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool_update = ToolUpdate(
            status="rejected",
            is_verified=False
        )
        tool = await crud.update(tool_id, tool_update)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        return tool_to_response(tool)


# =====================================================
# 用户管理 (仅管理员)
# =====================================================
@router.get("/users", status_code=status.HTTP_200_OK)
async def list_users(
    current_user: TokenData = Depends(AdminGuard),
    skip: int = 0,
    limit: int = 100
):
    """
    获取用户列表 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(User).offset(skip).limit(limit)
        result = await db.execute(stmt)
        users = result.scalars().all()

        return {
            "total": len(users),
            "users": [
                {
                    "id": u.id,
                    "email": u.email,
                    "username": u.username,
                    "role": u.role,
                    "is_active": u.is_active,
                    "created_at": u.created_at.isoformat() if u.created_at else None
                }
                for u in users
            ]
        }


@router.patch("/users/{user_id}/role", status_code=status.HTTP_200_OK)
async def update_user_role(
    user_id: int,
    role: str,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    修改用户角色 (仅管理员)
    """
    if role not in ["admin", "moderator", "user"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role"
        )

    async with async_session_maker() as db:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # 不能修改自己的角色
        if user.id == current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot modify your own role"
            )

        user.role = role
        await db.commit()

        return {"message": "Role updated", "user_id": user_id, "new_role": role}


# =====================================================
# 分类管理 API
# =====================================================
from app.models.tool import Category

class CategoryCreate(BaseModel):
    """分类创建"""
    name_en: str
    name_zh: str
    slug: str
    icon: Optional[str] = None
    parent_id: Optional[int] = None
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    """分类更新"""
    name_en: Optional[str] = None
    name_zh: Optional[str] = None
    slug: Optional[str] = None
    icon: Optional[str] = None
    parent_id: Optional[int] = None
    sort_order: Optional[int] = None


class CategoryResponse(BaseModel):
    """分类响应"""
    id: int
    name_en: str
    name_zh: str
    slug: str
    icon: Optional[str]
    parent_id: Optional[int]
    sort_order: int

    class Config:
        from_attributes = True


@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category: CategoryCreate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    创建分类 (仅管理员)
    """
    async with async_session_maker() as db:
        # 检查 slug 是否已存在
        stmt = select(Category).where(Category.slug == category.slug)
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分类slug已存在"
            )

        # 创建分类
        new_category = Category(
            name_en=category.name_en,
            name_zh=category.name_zh,
            slug=category.slug,
            icon=category.icon,
            parent_id=category.parent_id,
            sort_order=category.sort_order
        )
        db.add(new_category)
        await db.commit()
        await db.refresh(new_category)

        return new_category


@router.get("/categories", response_model=List[CategoryResponse])
async def list_categories(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取所有分类 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(Category).order_by(Category.sort_order)
        result = await db.execute(stmt)
        categories = result.scalars().all()
        return categories


@router.get("/categories/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取分类详情 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(Category).where(Category.id == category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在"
            )

        return category


@router.put("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    category_update: CategoryUpdate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    更新分类 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(Category).where(Category.id == category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在"
            )

        # 更新字段
        update_data = category_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(category, key, value)

        await db.commit()
        await db.refresh(category)

        return category


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    删除分类 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(Category).where(Category.id == category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分类不存在"
            )

        # 检查是否有工具使用此分类
        from app.models.tool import Tool
        stmt = select(Tool).where(Tool.category_id == category_id)
        result = await db.execute(stmt)
        tools = result.scalars().all()

        if tools:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该分类下有工具，无法删除"
            )

        await db.delete(category)
        await db.commit()

        return None


# =====================================================
# 工具官网映射管理 API
# =====================================================
from app.models.tool import Tool, ToolUrlMapping
from app.models.tool_submission import ToolSubmission
from datetime import datetime


class UrlMappingCreate(BaseModel):
    """官网映射创建"""
    github_repo: str
    official_url: str
    source: str = "manual"

    @field_validator('github_repo')
    @classmethod
    def validate_github_repo(cls, v: str) -> str:
        if not v or '/' not in v:
            raise ValueError('github_repo 格式应为 owner/repo')
        parts = v.split('/')
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError('github_repo 格式应为 owner/repo')
        return v.strip()

    @field_validator('official_url')
    @classmethod
    def validate_official_url(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('官网链接不能为空')
        v = v.strip()
        if not (v.startswith('http://') or v.startswith('https://')):
            raise ValueError('官网链接必须以 http:// 或 https:// 开头')
        return v


class UrlMappingUpdate(BaseModel):
    """官网映射更新"""
    official_url: Optional[str] = None
    is_active: Optional[bool] = None
    source: Optional[str] = None

    @field_validator('official_url')
    @classmethod
    def validate_official_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError('官网链接不能为空')
        return v.strip() if v else v


class UrlMappingResponse(BaseModel):
    """官网映射响应"""
    id: int
    github_repo: str
    official_url: str
    source: str
    is_active: bool
    last_updated: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


@router.post("/url-mappings", response_model=UrlMappingResponse, status_code=status.HTTP_201_CREATED)
async def create_url_mapping(
    mapping: UrlMappingCreate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    创建官网映射 (仅管理员)
    """
    async with async_session_maker() as db:
        # 检查是否已存在（使用小写比较）
        stmt = select(ToolUrlMapping).where(ToolUrlMapping.github_repo == mapping.github_repo.lower().strip())
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该 GitHub 仓库的映射已存在"
            )

        new_mapping = ToolUrlMapping(
            github_repo=mapping.github_repo.lower().strip(),
            official_url=mapping.official_url.strip(),
            source=mapping.source
        )
        db.add(new_mapping)
        await db.commit()
        await db.refresh(new_mapping)

        return new_mapping


@router.get("/url-mappings", response_model=List[UrlMappingResponse])
async def list_url_mappings(
    current_user: TokenData = Depends(AdminGuard),
    active_only: bool = True
):
    """
    获取所有官网映射 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(ToolUrlMapping)
        if active_only:
            stmt = stmt.where(ToolUrlMapping.is_active == True)
        stmt = stmt.order_by(ToolUrlMapping.github_repo)
        result = await db.execute(stmt)
        mappings = result.scalars().all()
        return mappings


@router.get("/url-mappings/{mapping_id}", response_model=UrlMappingResponse)
async def get_url_mapping(
    mapping_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取映射详情 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(ToolUrlMapping).where(ToolUrlMapping.id == mapping_id)
        result = await db.execute(stmt)
        mapping = result.scalar_one_or_none()

        if not mapping:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="映射不存在"
            )

        return mapping


@router.put("/url-mappings/{mapping_id}", response_model=UrlMappingResponse)
async def update_url_mapping(
    mapping_id: int,
    mapping_update: UrlMappingUpdate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    更新官网映射 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(ToolUrlMapping).where(ToolUrlMapping.id == mapping_id)
        result = await db.execute(stmt)
        mapping = result.scalar_one_or_none()

        if not mapping:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="映射不存在"
            )

        update_data = mapping_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(mapping, key, value)

        await db.commit()
        await db.refresh(mapping)

        return mapping


@router.delete("/url-mappings/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_url_mapping(
    mapping_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    删除官网映射 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(ToolUrlMapping).where(ToolUrlMapping.id == mapping_id)
        result = await db.execute(stmt)
        mapping = result.scalar_one_or_none()

        if not mapping:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="映射不存在"
            )

        await db.delete(mapping)
        await db.commit()

        return None


@router.post("/url-mappings/sync-from-github", status_code=status.HTTP_200_OK)
async def sync_url_mappings_from_github(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    从 GitHub API 同步官网链接到映射表 (仅管理员)
    从工具表中读取所有 github_repo，然后查询 GitHub API 获取 homepage
    """
    from app.services.github_sync_service import GitHubSyncService

    async with async_session_maker() as db:
        # 获取所有工具
        stmt = select(Tool).where(Tool.github_repo.isnot(None))
        result = await db.execute(stmt)
        tools = result.scalars().all()

        github_service = GitHubSyncService()
        updated_count = 0
        created_count = 0
        errors = []
        homepage_results = []

        # 并发查询 GitHub API（限制为5个并发）
        semaphore = asyncio.Semaphore(5)

        async def fetch_homepage(tool: Tool):
            async with semaphore:
                if not tool.github_repo:
                    return None
                try:
                    # Split "owner/repo" into two arguments
                    parts = tool.github_repo.split('/')
                    if len(parts) != 2:
                        return None
                    owner, repo = parts
                    repo_info = await github_service.github_client.get_repo_info(owner, repo)
                    return (tool.github_repo, repo_info.get("homepage"))
                except Exception as e:
                    errors.append(f"{tool.github_repo}: {str(e)}")
                    return None

        # 并发获取所有 homepage
        results = await asyncio.gather(*[fetch_homepage(t) for t in tools])
        homepage_results = [r for r in results if r is not None]

        # 批量处理结果（去重并统一仓库名大小写）
        processed_repos = set()
        for github_repo, homepage in homepage_results:
            if homepage:
                normalized_repo = github_repo.lower().strip()
                if normalized_repo in processed_repos:
                    continue
                processed_repos.add(normalized_repo)

                # 检查映射是否已存在（使用小写比较）
                stmt = select(ToolUrlMapping).where(
                    func.lower(ToolUrlMapping.github_repo) == normalized_repo
                )
                result = await db.execute(stmt)
                existing = result.scalar_one_or_none()

                if existing:
                    existing.official_url = homepage
                    existing.source = "github_api"
                    existing.last_updated = datetime.utcnow()
                    updated_count += 1
                else:
                    new_mapping = ToolUrlMapping(
                        github_repo=normalized_repo,
                        official_url=homepage,
                        source="github_api"
                    )
                    db.add(new_mapping)
                    created_count += 1

        await db.commit()

        return {
            "message": "同步完成",
            "created": created_count,
            "updated": updated_count,
            "errors": errors if errors else None
        }


# =====================================================
# 工具提交审核 API
# =====================================================
from app.models.tool_submission import ToolSubmission
from sqlalchemy import desc


class SubmissionReviewResponse(BaseModel):
    """提交审核响应"""
    id: int
    submitted_by: int
    name: str
    description: Optional[str] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    logo_url: Optional[str] = None
    download_url: Optional[str] = None
    programming_language: Optional[str] = None
    license: Optional[str] = None
    tags: Optional[str] = None
    category_id: Optional[int] = None
    status: str
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[str] = None
    review_comment: Optional[str] = None
    created_at: str
    updated_at: str
    submitter_username: Optional[str] = None
    submitter_email: Optional[str] = None

    class Config:
        from_attributes = True


class SubmissionListResponse(BaseModel):
    """提交列表响应"""
    submissions: List[SubmissionReviewResponse]
    total: int
    page: int
    limit: int
    pages: int


def submission_to_review_response(submission: ToolSubmission, submitter: Optional[User] = None) -> SubmissionReviewResponse:
    """将 ToolSubmission 转换为审核响应"""
    return SubmissionReviewResponse(
        id=submission.id,
        submitted_by=submission.submitted_by,
        name=submission.name,
        description=submission.description,
        github_repo=submission.github_repo,
        official_url=submission.official_url,
        logo_url=submission.logo_url,
        download_url=submission.download_url,
        programming_language=submission.programming_language,
        license=submission.license,
        tags=submission.tags,
        category_id=submission.category_id,
        status=submission.status,
        reviewed_by=submission.reviewed_by,
        reviewed_at=submission.reviewed_at.isoformat() if submission.reviewed_at else None,
        review_comment=submission.review_comment,
        created_at=submission.created_at.isoformat() if submission.created_at else None,
        updated_at=submission.updated_at.isoformat() if submission.updated_at else None,
        submitter_username=submitter.username if submitter else None,
        submitter_email=submitter.email if submitter else None,
    )


@router.get("/submissions/pending", response_model=SubmissionListResponse)
async def list_pending_submissions(
    current_user: TokenData = Depends(AdminGuard),
    page: int = 1,
    limit: int = 20
):
    """
    获取待审核的提交列表 (仅管理员)

    返回所有待审核的提交，按创建时间倒序排列
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    offset = (page - 1) * limit

    async with async_session_maker() as db:
        # 获取总数
        count_stmt = select(ToolSubmission).where(ToolSubmission.status == "pending")
        count_result = await db.execute(count_stmt)
        total = len(count_result.scalars().all())

        # 获取列表
        stmt = (
            select(ToolSubmission)
            .where(ToolSubmission.status == "pending")
            .order_by(desc(ToolSubmission.created_at))
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        submissions = result.scalars().all()

        # 收集 submitter 信息
        submission_responses = []
        for sub in submissions:
            user_stmt = select(User).where(User.id == sub.submitted_by)
            user_result = await db.execute(user_stmt)
            submitter = user_result.scalar_one_or_none()
            submission_responses.append(submission_to_review_response(sub, submitter))

        return SubmissionListResponse(
            submissions=submission_responses,
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit if total > 0 else 0,
        )


@router.get("/submissions/all", response_model=SubmissionListResponse)
async def list_all_submissions(
    current_user: TokenData = Depends(AdminGuard),
    page: int = 1,
    limit: int = 20,
    status_filter: Optional[str] = None
):
    """
    获取所有提交列表 (仅管理员)

    支持按状态筛选
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    offset = (page - 1) * limit

    async with async_session_maker() as db:
        # 构建查询
        base_stmt = select(ToolSubmission)
        if status_filter:
            base_stmt = base_stmt.where(ToolSubmission.status == status_filter)

        # 获取总数
        count_stmt = base_stmt
        count_result = await db.execute(count_stmt)
        total = len(count_result.scalars().all())

        # 获取列表
        stmt = (
            base_stmt
            .order_by(desc(ToolSubmission.created_at))
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        submissions = result.scalars().all()

        # 收集 submitter 信息
        submission_responses = []
        for sub in submissions:
            user_stmt = select(User).where(User.id == sub.submitted_by)
            user_result = await db.execute(user_stmt)
            submitter = user_result.scalar_one_or_none()
            submission_responses.append(submission_to_review_response(sub, submitter))

        return SubmissionListResponse(
            submissions=submission_responses,
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit if total > 0 else 0,
        )


@router.get("/submissions/{submission_id}", response_model=SubmissionReviewResponse)
async def get_submission_detail(
    submission_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取提交详情 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(ToolSubmission).where(ToolSubmission.id == submission_id)
        result = await db.execute(stmt)
        submission = result.scalar_one_or_none()

        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="提交记录不存在"
            )

        # 获取 submitter 信息
        user_stmt = select(User).where(User.id == submission.submitted_by)
        user_result = await db.execute(user_stmt)
        submitter = user_result.scalar_one_or_none()

        return submission_to_review_response(submission, submitter)


@router.post("/submissions/{submission_id}/approve", response_model=SubmissionReviewResponse)
async def approve_submission(
    submission_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    审核通过提交 (仅管理员)

    将提交标记为 approved，并可选添加评论
    """
    async with async_session_maker() as db:
        stmt = select(ToolSubmission).where(ToolSubmission.id == submission_id)
        result = await db.execute(stmt)
        submission = result.scalar_one_or_none()

        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="提交记录不存在"
            )

        if submission.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能审核待处理的提交"
            )

        submission.status = "approved"
        submission.reviewed_by = current_user.user_id
        submission.reviewed_at = datetime.utcnow()

        await db.commit()
        await db.refresh(submission)

        # 获取 submitter 信息
        user_stmt = select(User).where(User.id == submission.submitted_by)
        user_result = await db.execute(user_stmt)
        submitter = user_result.scalar_one_or_none()

        return submission_to_review_response(submission, submitter)


@router.post("/submissions/{submission_id}/reject", response_model=SubmissionReviewResponse)
async def reject_submission(
    submission_id: int,
    reason: Optional[str] = None,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    审核拒绝提交 (仅管理员)

    将提交标记为 rejected，并记录拒绝原因
    """
    async with async_session_maker() as db:
        stmt = select(ToolSubmission).where(ToolSubmission.id == submission_id)
        result = await db.execute(stmt)
        submission = result.scalar_one_or_none()

        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="提交记录不存在"
            )

        if submission.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能审核待处理的提交"
            )

        submission.status = "rejected"
        submission.reviewed_by = current_user.user_id
        submission.reviewed_at = datetime.utcnow()
        submission.review_comment = reason

        await db.commit()
        await db.refresh(submission)

        # 获取 submitter 信息
        user_stmt = select(User).where(User.id == submission.submitted_by)
        user_result = await db.execute(user_stmt)
        submitter = user_result.scalar_one_or_none()

        return submission_to_review_response(submission, submitter)
