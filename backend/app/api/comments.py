from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import and_, select

from app.core.security import TokenData, get_current_user
from app.db.database import async_session_maker
from app.models.tool import Comment, Tool
from app.models.user import User

router = APIRouter(prefix="/api/tools", tags=["comments"])


class CommentCreate(BaseModel):
    content: str
    rating: Optional[int] = None
    parent_id: Optional[int] = None


class CommentUpdate(BaseModel):
    content: Optional[str] = None
    rating: Optional[int] = None


class CommentResponse(BaseModel):
    id: int
    tool_id: int
    user_id: int
    parent_id: Optional[int]
    rating: Optional[int]
    content: str
    is_edited: bool
    is_pinned: bool
    is_deleted: bool
    created_at: str
    updated_at: str
    user: Optional[dict] = None
    replies: Optional[List[dict]] = None


def _build_comment_payload(comment: Comment, user: Optional[User], replies: Optional[list] = None) -> dict:
    return {
        "id": comment.id,
        "tool_id": comment.tool_id,
        "user_id": comment.user_id,
        "parent_id": comment.parent_id,
        "rating": comment.rating,
        "content": comment.content,
        "is_edited": bool(comment.is_edited),
        "is_pinned": bool(comment.is_pinned),
        "is_deleted": bool(comment.is_deleted),
        "created_at": comment.created_at.isoformat() if comment.created_at else "",
        "updated_at": comment.updated_at.isoformat() if comment.updated_at else "",
        "user": {
            "id": user.id if user else comment.user_id,
            "username": user.username if user else None,
            "avatar_url": user.avatar_url if user else None,
        },
        "replies": replies,
    }


@router.get("/{tool_id}/comments", response_model=dict)
async def get_tool_comments(tool_id: int, page: int = 1, limit: int = 20):
    """List top-level comments and replies for a tool."""
    offset = (page - 1) * limit

    async with async_session_maker() as db:
        comments_stmt = (
            select(Comment, User)
            .join(User, User.id == Comment.user_id, isouter=True)
            .where(
                Comment.tool_id == tool_id,
                Comment.parent_id.is_(None),
                Comment.is_deleted.is_(False),
            )
            .order_by(Comment.is_pinned.desc(), Comment.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        comment_rows = (await db.execute(comments_stmt)).all()

        total_stmt = select(Comment.id).where(
            Comment.tool_id == tool_id,
            Comment.parent_id.is_(None),
            Comment.is_deleted.is_(False),
        )
        total = len((await db.execute(total_stmt)).scalars().all())

        parent_ids = [comment.id for comment, _ in comment_rows]
        replies_by_parent = {}
        if parent_ids:
            replies_stmt = (
                select(Comment, User)
                .join(User, User.id == Comment.user_id, isouter=True)
                .where(
                    Comment.parent_id.in_(parent_ids),
                    Comment.is_deleted.is_(False),
                )
                .order_by(Comment.created_at.asc())
            )
            for reply, user in (await db.execute(replies_stmt)).all():
                replies_by_parent.setdefault(reply.parent_id, []).append(
                    _build_comment_payload(reply, user, replies=None)
                )

    comments = []
    for comment, user in comment_rows:
        comments.append(
            _build_comment_payload(
                comment,
                user,
                replies=replies_by_parent.get(comment.id, []),
            )
        )

    return {"comments": comments, "total": total}


@router.post("/{tool_id}/comments", response_model=CommentResponse)
async def create_comment(
    tool_id: int,
    comment: CommentCreate,
    current_user: TokenData = Depends(get_current_user),
):
    """Create a comment for a tool."""
    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        new_comment = Comment(
            tool_id=tool_id,
            user_id=current_user.user_id,
            parent_id=comment.parent_id,
            rating=comment.rating,
            content=comment.content,
            is_deleted=False,
        )
        db.add(new_comment)

        if comment.rating is not None:
            tool.rating_count = (tool.rating_count or 0) + 1
            tool.rating_sum = (tool.rating_sum or 0) + comment.rating

        await db.commit()
        await db.refresh(new_comment)

        user = await db.get(User, current_user.user_id)
        return _build_comment_payload(new_comment, user, replies=None)


@router.put("/comments/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: int,
    comment: CommentUpdate,
    current_user: TokenData = Depends(get_current_user),
):
    """Update the current user's comment."""
    async with async_session_maker() as db:
        stmt = select(Comment).where(
            Comment.id == comment_id,
            Comment.user_id == current_user.user_id,
            Comment.is_deleted.is_(False),
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if not existing:
            raise HTTPException(status_code=404, detail="Comment not found or access denied")

        if comment.rating is not None and comment.rating != existing.rating:
            tool = await db.get(Tool, existing.tool_id)
            old_rating = existing.rating
            if old_rating is None:
                tool.rating_count = (tool.rating_count or 0) + 1
                tool.rating_sum = (tool.rating_sum or 0) + comment.rating
            else:
                tool.rating_sum = (tool.rating_sum or 0) - old_rating + comment.rating
            existing.rating = comment.rating

        if comment.content is not None:
            existing.content = comment.content

        existing.is_edited = True
        existing.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(existing)

        user = await db.get(User, current_user.user_id)
        return _build_comment_payload(existing, user, replies=None)


@router.delete("/comments/{comment_id}")
async def delete_comment(comment_id: int, current_user: TokenData = Depends(get_current_user)):
    """Soft-delete the current user's or any comment if admin."""
    async with async_session_maker() as db:
        stmt = select(Comment).where(Comment.id == comment_id)
        existing = (await db.execute(stmt)).scalar_one_or_none()
        
        if not existing:
            raise HTTPException(status_code=404, detail="Comment not found")
            
        if existing.user_id != current_user.user_id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Access denied: Cannot delete other user's comment")

        existing.is_deleted = True
        existing.deleted_at = datetime.utcnow()

        if existing.rating is not None:
            tool = await db.get(Tool, existing.tool_id)
            tool.rating_count = max((tool.rating_count or 0) - 1, 0)
            tool.rating_sum = max((tool.rating_sum or 0) - existing.rating, 0)

        await db.commit()

    return {"status": "success"}
