"""
工具提交 API (用户接口)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime

from app.core.security import get_current_user, TokenData
from app.db.database import async_session_maker
from app.models.tool_submission import ToolSubmission
from app.models.tool import Category
from sqlalchemy import select, desc

router = APIRouter(prefix="/api/submissions", tags=["Tool Submissions"])


# =====================================================
# Schemas
# =====================================================
class SubmissionCreate(BaseModel):
    """提交创建"""
    name: str
    description: Optional[str] = None
    github_repo: Optional[str] = None
    official_url: Optional[str] = None
    logo_url: Optional[str] = None
    download_url: Optional[str] = None
    programming_language: Optional[str] = None
    license: Optional[str] = None
    tags: Optional[str] = None  # 逗号分隔
    category_id: Optional[int] = None


class SubmissionResponse(BaseModel):
    """提交响应"""
    id: int
    submitted_by: int
    github_repo: Optional[str] = None
    name: str
    description: Optional[str] = None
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

    class Config:
        from_attributes = True


class SubmissionListResponse(BaseModel):
    """提交列表响应"""
    submissions: List[SubmissionResponse]
    total: int
    page: int
    limit: int
    pages: int


# =====================================================
# 辅助函数
# =====================================================
def submission_to_response(submission: ToolSubmission) -> SubmissionResponse:
    """将 ToolSubmission 对象转换为 SubmissionResponse"""
    return SubmissionResponse(
        id=submission.id,
        submitted_by=submission.submitted_by,
        github_repo=submission.github_repo,
        name=submission.name,
        description=submission.description,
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
    )


# =====================================================
# API Endpoints
# =====================================================
@router.post("/", response_model=SubmissionResponse, status_code=status.HTTP_201_CREATED)
async def create_submission(
    submission: SubmissionCreate,
    current_user: TokenData = Depends(get_current_user)
):
    """
    用户提交工具

    登录用户可以提交工具，等待管理员审核
    """
    # 至少需要一个名称
    if not submission.name or not submission.name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="工具名称为必填项"
        )

    # 如果提供了 GitHub 仓库，验证格式
    if submission.github_repo:
        parts = submission.github_repo.strip().split('/')
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GitHub 仓库格式应为 owner/repo"
            )
        submission.github_repo = submission.github_repo.strip().lower()

    # 如果提供了官网链接，验证格式
    if submission.official_url:
        url = submission.official_url.strip()
        if not (url.startswith('http://') or url.startswith('https://')):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="官网链接必须以 http:// 或 https:// 开头"
            )

    async with async_session_maker() as db:
        new_submission = ToolSubmission(
            submitted_by=current_user.user_id,
            name=submission.name.strip(),
            description=submission.description.strip() if submission.description else None,
            github_repo=submission.github_repo,
            official_url=submission.official_url.strip() if submission.official_url else None,
            logo_url=submission.logo_url.strip() if submission.logo_url else None,
            download_url=submission.download_url.strip() if submission.download_url else None,
            programming_language=submission.programming_language.strip() if submission.programming_language else None,
            license=submission.license.strip() if submission.license else None,
            tags=submission.tags.strip() if submission.tags else None,
            category_id=submission.category_id,
            status="pending",
        )
        db.add(new_submission)
        await db.commit()
        await db.refresh(new_submission)

        return submission_to_response(new_submission)


@router.get("/", response_model=SubmissionListResponse)
async def list_my_submissions(
    current_user: TokenData = Depends(get_current_user),
    page: int = 1,
    limit: int = 20
):
    """
    获取当前用户的提交列表（分页）

    按创建时间倒序排列
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    offset = (page - 1) * limit

    async with async_session_maker() as db:
        # 获取总数
        count_stmt = select(ToolSubmission).where(
            ToolSubmission.submitted_by == current_user.user_id
        )
        count_result = await db.execute(count_stmt)
        total = len(count_result.scalars().all())

        # 获取列表
        stmt = (
            select(ToolSubmission)
            .where(ToolSubmission.submitted_by == current_user.user_id)
            .order_by(desc(ToolSubmission.created_at))
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        submissions = result.scalars().all()

        return SubmissionListResponse(
            submissions=[submission_to_response(s) for s in submissions],
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit if total > 0 else 0,
        )


@router.get("/{submission_id}", response_model=SubmissionResponse)
async def get_submission(
    submission_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """
    获取提交详情

    用户只能查看自己的提交
    """
    async with async_session_maker() as db:
        stmt = select(ToolSubmission).where(
            ToolSubmission.id == submission_id,
            ToolSubmission.submitted_by == current_user.user_id
        )
        result = await db.execute(stmt)
        submission = result.scalar_one_or_none()

        if not submission:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="提交记录不存在"
            )

        return submission_to_response(submission)
