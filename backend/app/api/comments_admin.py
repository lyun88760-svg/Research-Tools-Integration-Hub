"""
评论管理 API (管理员接口)
评论审核、删除等管理功能
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List

from app.core.security import TokenData
from app.api.dependencies import AdminGuard

router = APIRouter(prefix="/api/admin/comments", tags=["Admin - Comments Management"])


# =====================================================
# Schemas
# =====================================================
class CommentAdminResponse(BaseModel):
    """评论管理响应"""
    id: int
    tool_id: int
    user_id: int
    content: str
    rating: Optional[int]
    is_pinned: bool
    is_deleted: bool
    is_edited: bool
    created_at: str
    username: str
    tool_name: Optional[str] = None


class CommentListResponse(BaseModel):
    """评论列表响应"""
    comments: List[CommentAdminResponse]
    total: int
    page: int
    limit: int
    pages: int


class CommentActionResponse(BaseModel):
    """评论操作响应"""
    status: str
    message: str


# =====================================================
# API Endpoints
# =====================================================
@router.get("", response_model=CommentListResponse)
async def list_all_comments(
    current_user: TokenData = Depends(AdminGuard),
    page: int = 1,
    limit: int = 20,
    tool_id: Optional[int] = None,
    is_deleted: Optional[bool] = None,
):
    """
    获取所有评论列表 (仅管理员)

    支持按工具ID筛选、按是否删除筛选
    """
    import sqlite3
    from datetime import datetime

    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    offset = (page - 1) * limit
    db_path = "data/research_tools.db"

    # 构建查询条件
    conditions = []
    params = []

    if tool_id is not None:
        conditions.append("c.tool_id = ?")
        params.append(tool_id)
    if is_deleted is not None:
        conditions.append("c.is_deleted = ?")
        params.append(1 if is_deleted else 0)

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # 获取总数
    count_query = f"""
        SELECT COUNT(*) FROM comments c
        WHERE {where_clause}
    """
    total = conn.execute(count_query, params).fetchone()[0]

    # 获取评论列表
    query = f"""
        SELECT c.*, u.username, tt.name AS tool_name
        FROM comments c
        LEFT JOIN users u ON c.user_id = u.id
        LEFT JOIN tool_translations tt ON c.tool_id = tt.tool_id AND tt.locale = 'zh'
        WHERE {where_clause}
        ORDER BY c.created_at DESC
        LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])

    rows = conn.execute(query, params).fetchall()
    conn.close()

    comments = []
    for row in rows:
        comments.append(CommentAdminResponse(
            id=row["id"],
            tool_id=row["tool_id"],
            user_id=row["user_id"],
            content=row["content"],
            rating=row["rating"],
            is_pinned=bool(row["is_pinned"]),
            is_deleted=bool(row["is_deleted"]),
            is_edited=bool(row["is_edited"]),
            created_at=row["created_at"],
            username=row["username"],
            tool_name=row["tool_name"],
        ))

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
    """
    置顶/取消置顶评论 (仅管理员)
    """
    import sqlite3
    from datetime import datetime

    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 检查评论是否存在
    existing = cursor.execute(
        "SELECT id, is_pinned FROM comments WHERE id = ?", (comment_id,)
    ).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="评论不存在")

    # 切换置顶状态
    new_pinned = 1 if not existing["is_pinned"] else 0
    cursor.execute(
        "UPDATE comments SET is_pinned = ? WHERE id = ?",
        (new_pinned, comment_id)
    )

    conn.commit()
    conn.close()

    action = "置顶" if new_pinned else "取消置顶"
    return CommentActionResponse(
        status="success",
        message=f"评论已{action}"
    )


@router.delete("/{comment_id}", response_model=CommentActionResponse)
async def delete_comment_admin(
    comment_id: int,
    current_user: TokenData = Depends(AdminGuard),
):
    """
    删除评论 (仅管理员) - 硬删除
    """
    import sqlite3
    from datetime import datetime

    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 检查评论是否存在
    existing = cursor.execute(
        "SELECT * FROM comments WHERE id = ?", (comment_id,)
    ).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="评论不存在")

    # 如果有评分，更新工具评分统计
    if existing["rating"] is not None:
        cursor.execute("""
            UPDATE tools
            SET rating_count = rating_count - 1,
                rating_sum = rating_sum - ?
            WHERE id = ?
        """, (existing["rating"], existing["tool_id"]))

    # 硬删除
    cursor.execute("DELETE FROM comments WHERE id = ?", (comment_id,))

    conn.commit()
    conn.close()

    return CommentActionResponse(
        status="success",
        message="评论已删除"
    )
