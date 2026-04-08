"""Admin comment management API."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import and_, func, select

from app.api.dependencies import AdminGuard
from app.core.security import TokenData
from app.db.database import async_session_maker
from app.models.tool import Comment, Tool, ToolTranslation
from app.models.user import User

router = APIRouter(prefix="/api/admin/comments", tags=["Admin - Comments Management"])


class CommentAdminResponse(BaseModel):
    id: int
    tool_id: int
    user_id: int
    content: str
    rating: Optional[int]
    is_pinned: bool
    is_deleted: bool
    is_edited: bool
    created_at: str
    username: Optional[str]
    tool_name: Optional[str] = None


class CommentListResponse(BaseModel):
    comments: List[CommentAdminResponse]
    total: int
    page: int
    limit: int
    pages: int


class CommentActionResponse(BaseModel):
    status: str
    message: str


@router.get("", response_model=CommentListResponse)
async def list_all_comments(
    current_user: TokenData = Depends(AdminGuard),
    page: int = 1,
    limit: int = 20,
    tool_id: Optional[int] = None,
    is_deleted: Optional[bool] = None,
):
    """List comments for admins with optional filters."""
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    offset = (page - 1) * limit
    filters = []
    if tool_id is not None:
        filters.append(Comment.tool_id == tool_id)
    if is_deleted is not None:
        filters.append(Comment.is_deleted.is_(is_deleted))

    async with async_session_maker() as db:
        count_stmt = select(func.count(Comment.id))
        if filters:
            count_stmt = count_stmt.where(and_(*filters))
        total = (await db.execute(count_stmt)).scalar_one()

        stmt = (
            select(Comment, User.username, ToolTranslation.name)
            .outerjoin(User, User.id == Comment.user_id)
            .outerjoin(
                ToolTranslation,
                and_(ToolTranslation.tool_id == Comment.tool_id, ToolTranslation.locale == "zh"),
            )
            .order_by(Comment.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        if filters:
            stmt = stmt.where(and_(*filters))

        rows = (await db.execute(stmt)).all()

    comments = [
        CommentAdminResponse(
            id=comment.id,
            tool_id=comment.tool_id,
            user_id=comment.user_id,
            content=comment.content,
            rating=comment.rating,
            is_pinned=bool(comment.is_pinned),
            is_deleted=bool(comment.is_deleted),
            is_edited=bool(comment.is_edited),
            created_at=comment.created_at.isoformat() if comment.created_at else "",
            username=username,
            tool_name=tool_name,
        )
        for comment, username, tool_name in rows
    ]

    return CommentListResponse(
        comments=comments,
        total=total,
        page=page,
        limit=limit,
        pages=(total + limit - 1) // limit if total > 0 else 0,
    )


@router.patch("/{comment_id}/pin", response_model=CommentActionResponse)
async def pin_comment(
    comment_id: int,
    current_user: TokenData = Depends(AdminGuard),
):
    """Toggle a comment's pinned state."""
    async with async_session_maker() as db:
        comment = await db.get(Comment, comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")

        comment.is_pinned = not bool(comment.is_pinned)
        await db.commit()

    return CommentActionResponse(
        status="success",
        message="Comment pinned" if comment.is_pinned else "Comment unpinned",
    )


@router.delete("/{comment_id}", response_model=CommentActionResponse)
async def delete_comment_admin(
    comment_id: int,
    current_user: TokenData = Depends(AdminGuard),
):
    """Hard-delete a comment as admin."""
    async with async_session_maker() as db:
        comment = await db.get(Comment, comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")

        if comment.rating is not None:
            tool = await db.get(Tool, comment.tool_id)
            if tool:
                tool.rating_count = max((tool.rating_count or 0) - 1, 0)
                tool.rating_sum = max((tool.rating_sum or 0) - comment.rating, 0)

        await db.delete(comment)
        await db.commit()

    return CommentActionResponse(status="success", message="Comment deleted")
