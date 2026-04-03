"""
用户收藏 API
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List

from app.core.security import get_current_user, TokenData

router = APIRouter(prefix="/api/favorites", tags=["favorites"])


# =====================================================
# Schemas
# =====================================================
class FavoriteResponse(BaseModel):
    id: int
    tool_id: int
    user_id: int
    created_at: str


# =====================================================
# 数据库操作
# =====================================================
def get_db():
    """获取数据库连接"""
    import sqlite3
    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# =====================================================
# API Endpoints
# =====================================================
@router.get("", response_model=dict)
async def get_favorites(current_user: TokenData = Depends(get_current_user)):
    """获取当前用户的所有收藏"""
    conn = get_db()
    cursor = conn.cursor()

    # 获取用户收藏的工具ID列表
    favorites = cursor.execute("""
        SELECT uf.id, uf.tool_id, uf.created_at,
               tt.name, tt.description, tt.tags,
               t.github_stars, t.current_version, t.logo_url,
               t.github_repo
        FROM user_favorites uf
        JOIN tools t ON uf.tool_id = t.id
        LEFT JOIN tool_translations tt ON t.id = tt.tool_id AND tt.locale = 'zh'
        WHERE uf.user_id = ?
        ORDER BY uf.created_at DESC
    """, (current_user.user_id,)).fetchall()

    conn.close()

    result = []
    for row in favorites:
        item = dict(row)
        # 构造简化的工具对象
        item["tool"] = {
            "id": row["tool_id"],
            "name": row["name"],
            "description": row["description"],
            "tags": row["tags"],
            "github_stars": row["github_stars"],
            "current_version": row["current_version"],
            "logo_url": row["logo_url"],
            "github_repo": row["github_repo"],
        }
        result.append(item)

    return {"favorites": result}


@router.post("/{tool_id}")
async def add_favorite(
    tool_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """添加收藏"""
    import sqlite3
    from datetime import datetime

    conn = get_db()
    cursor = conn.cursor()

    # 检查工具是否存在
    tool = cursor.execute("SELECT id FROM tools WHERE id = ?", (tool_id,)).fetchone()
    if not tool:
        conn.close()
        raise HTTPException(status_code=404, detail="Tool not found")

    # 检查是否已经收藏
    existing = cursor.execute("""
        SELECT id FROM user_favorites WHERE user_id = ? AND tool_id = ?
    """, (current_user.user_id, tool_id)).fetchone()

    if existing:
        conn.close()
        return {"status": "success", "message": "Already favorited"}

    # 添加收藏
    now = datetime.utcnow().isoformat()
    cursor.execute("""
        INSERT INTO user_favorites (user_id, tool_id, created_at)
        VALUES (?, ?, ?)
    """, (current_user.user_id, tool_id, now))

    conn.commit()
    conn.close()

    return {"status": "success", "message": "Added to favorites"}


@router.delete("/{tool_id}")
async def remove_favorite(
    tool_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """取消收藏"""
    conn = get_db()
    cursor = conn.cursor()

    # 检查是否已收藏
    existing = cursor.execute("""
        SELECT id FROM user_favorites WHERE user_id = ? AND tool_id = ?
    """, (current_user.user_id, tool_id)).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Favorite not found")

    # 删除收藏
    cursor.execute("""
        DELETE FROM user_favorites WHERE user_id = ? AND tool_id = ?
    """, (current_user.user_id, tool_id))

    conn.commit()
    conn.close()

    return {"status": "success", "message": "Removed from favorites"}


@router.get("/check/{tool_id}")
async def check_favorite(
    tool_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """检查是否已收藏"""
    conn = get_db()
    cursor = conn.cursor()

    existing = cursor.execute("""
        SELECT id FROM user_favorites WHERE user_id = ? AND tool_id = ?
    """, (current_user.user_id, tool_id)).fetchone()

    conn.close()

    return {"is_favorited": existing is not None}
