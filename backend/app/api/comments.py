from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.security import get_current_user, TokenData

router = APIRouter(prefix="/api/tools", tags=["comments"])


# =====================================================
# Schemas
# =====================================================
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


# =====================================================
# API Endpoints
# =====================================================
@router.get("/{tool_id}/comments", response_model=dict)
async def get_tool_comments(
    tool_id: int,
    page: int = 1,
    limit: int = 20,
):
    """获取工具的评论列表"""
    import sqlite3

    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # 获取评论
    offset = (page - 1) * limit
    comments = conn.execute("""
        SELECT c.*, u.username, u.avatar_url
        FROM comments c
        LEFT JOIN users u ON c.user_id = u.id
        WHERE c.tool_id = ? AND c.parent_id IS NULL AND c.is_deleted = 0
        ORDER BY c.created_at DESC
        LIMIT ? OFFSET ?
    """, (tool_id, limit, offset)).fetchall()

    # 获取总数
    total = conn.execute("""
        SELECT COUNT(*) FROM comments
        WHERE tool_id = ? AND parent_id IS NULL AND is_deleted = 0
    """, (tool_id,)).fetchone()[0]

    conn.close()

    result = []
    for row in comments:
        comment_dict = dict(row)
        comment_dict["user"] = {
            "id": row["user_id"],
            "username": row["username"],
            "avatar_url": row["avatar_url"]
        }

        # 获取回复
        conn2 = sqlite3.connect(db_path)
        conn2.row_factory = sqlite3.Row
        replies = conn2.execute("""
            SELECT c.*, u.username, u.avatar_url
            FROM comments c
            LEFT JOIN users u ON c.user_id = u.id
            WHERE c.parent_id = ? AND c.is_deleted = 0
            ORDER BY c.created_at ASC
        """, (row["id"],)).fetchall()

        if replies:
            comment_dict["replies"] = []
            for reply in replies:
                reply_dict = dict(reply)
                reply_dict["user"] = {
                    "id": reply["user_id"],
                    "username": reply["username"],
                    "avatar_url": reply["avatar_url"]
                }
                comment_dict["replies"].append(reply_dict)

        conn2.close()
        result.append(comment_dict)

    return {"comments": result, "total": total}


@router.post("/{tool_id}/comments", response_model=CommentResponse)
async def create_comment(
    tool_id: int,
    comment: CommentCreate,
    current_user: TokenData = Depends(get_current_user)
):
    """添加评论"""
    import sqlite3
    from datetime import datetime

    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 验证工具存在
    tool = cursor.execute("SELECT id FROM tools WHERE id = ?", (tool_id,)).fetchone()
    if not tool:
        conn.close()
        raise HTTPException(status_code=404, detail="Tool not found")

    # 创建评论
    now = datetime.utcnow().isoformat()
    cursor.execute("""
        INSERT INTO comments (tool_id, user_id, parent_id, rating, content, is_deleted, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 0, ?, ?)
    """, (tool_id, current_user.user_id, comment.parent_id, comment.rating, comment.content, now, now))

    comment_id = cursor.lastrowid

    # 如果有评分，更新工具的评分统计
    if comment.rating:
        cursor.execute("""
            UPDATE tools
            SET rating_count = rating_count + 1,
                rating_sum = rating_sum + ?
            WHERE id = ?
        """, (comment.rating, tool_id))

    conn.commit()

    # 获取创建的评论
    new_comment = cursor.execute("""
        SELECT c.*, u.username, u.avatar_url
        FROM comments c
        LEFT JOIN users u ON c.user_id = u.id
        WHERE c.id = ?
    """, (comment_id,)).fetchone()

    # 转换为字典
    new_comment = dict(new_comment) if new_comment else {}

    conn.close()

    return {
        "id": new_comment.get("id"),
        "tool_id": new_comment.get("tool_id"),
        "user_id": new_comment.get("user_id"),
        "parent_id": new_comment.get("parent_id"),
        "rating": new_comment.get("rating"),
        "content": new_comment.get("content"),
        "is_edited": bool(new_comment.get("is_edited")),
        "is_pinned": bool(new_comment.get("is_pinned")),
        "is_deleted": bool(new_comment.get("is_deleted")),
        "created_at": new_comment.get("created_at"),
        "updated_at": new_comment.get("updated_at"),
        "user": {
            "id": new_comment.get("user_id"),
            "username": new_comment.get("username"),
            "avatar_url": new_comment.get("avatar_url")
        }
    }


@router.put("/comments/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: int,
    comment: CommentUpdate,
    current_user: TokenData = Depends(get_current_user)
):
    """更新评论"""
    import sqlite3
    from datetime import datetime

    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 验证评论存在且属于当前用户
    existing = cursor.execute("""
        SELECT * FROM comments WHERE id = ? AND user_id = ? AND is_deleted = 0
    """, (comment_id, current_user.user_id)).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Comment not found or access denied")

    # 更新评分时需要调整工具的评分统计
    if comment.rating is not None and comment.rating != existing["rating"]:
        old_rating = existing["rating"] or 0
        diff = comment.rating - old_rating
        cursor.execute("""
            UPDATE tools SET rating_sum = rating_sum + ? WHERE id = ?
        """, (diff, existing["tool_id"]))

    # 更新评论
    now = datetime.utcnow().isoformat()
    cursor.execute("""
        UPDATE comments
        SET content = COALESCE(?, content),
            rating = COALESCE(?, rating),
            is_edited = 1,
            updated_at = ?
        WHERE id = ?
    """, (comment.content, comment.rating, now, comment_id))

    # 返回更新后的完整评论，满足 response_model
    updated_comment = cursor.execute("""
        SELECT c.*, u.username, u.avatar_url
        FROM comments c
        LEFT JOIN users u ON c.user_id = u.id
        WHERE c.id = ?
    """, (comment_id,)).fetchone()

    conn.commit()
    conn.close()

    if not updated_comment:
        raise HTTPException(status_code=404, detail="Comment not found after update")

    updated = dict(updated_comment)
    return {
        "id": updated.get("id"),
        "tool_id": updated.get("tool_id"),
        "user_id": updated.get("user_id"),
        "parent_id": updated.get("parent_id"),
        "rating": updated.get("rating"),
        "content": updated.get("content"),
        "is_edited": bool(updated.get("is_edited")),
        "is_pinned": bool(updated.get("is_pinned")),
        "is_deleted": bool(updated.get("is_deleted")),
        "created_at": updated.get("created_at"),
        "updated_at": updated.get("updated_at"),
        "user": {
            "id": updated.get("user_id"),
            "username": updated.get("username"),
            "avatar_url": updated.get("avatar_url")
        }
    }


@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """删除评论"""
    import sqlite3

    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 验证评论存在且属于当前用户
    existing = cursor.execute("""
        SELECT * FROM comments WHERE id = ? AND user_id = ?
    """, (comment_id, current_user.user_id)).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Comment not found or access denied")

    # 软删除
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    cursor.execute("""
        UPDATE comments SET is_deleted = 1, deleted_at = ? WHERE id = ?
    """, (now, comment_id))

    # 如果有评分，减少工具的评分统计
    if existing["rating"] is not None:
        cursor.execute("""
            UPDATE tools
            SET rating_count = rating_count - 1,
                rating_sum = rating_sum - ?
            WHERE id = ?
        """, (existing["rating"], existing["tool_id"]))

    conn.commit()
    conn.close()

    return {"status": "success"}
