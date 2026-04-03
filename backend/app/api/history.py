"""
用户浏览历史 API
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.core.security import get_current_user, TokenData

router = APIRouter(prefix="/api/history", tags=["history"])


# =====================================================
# Schemas
# =====================================================
class BrowseHistoryResponse(BaseModel):
    id: int
    tool_id: int
    user_id: int
    created_at: str
    tool: Optional[dict] = None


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
async def get_history(current_user: TokenData = Depends(get_current_user)):
    """获取当前用户的所有浏览历史"""
    conn = get_db()
    cursor = conn.cursor()

    # 获取用户浏览历史，按时间倒序
    history = cursor.execute("""
        SELECT bh.id, bh.tool_id, bh.user_id, bh.created_at,
               tt.name, tt.description, tt.tags,
               t.github_stars, t.current_version, t.logo_url,
               t.github_repo, t.official_url
        FROM browse_history bh
        JOIN tools t ON bh.tool_id = t.id
        LEFT JOIN tool_translations tt ON t.id = tt.tool_id AND tt.locale = 'zh'
        WHERE bh.user_id = ?
        ORDER BY bh.created_at DESC
        LIMIT 100
    """, (current_user.user_id,)).fetchall()

    conn.close()

    result = []
    for row in history:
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
            "official_url": row["official_url"],
        }
        result.append(item)

    return {"history": result}


@router.post("/{tool_id}")
async def add_history(
    tool_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """记录浏览历史（同一工具重复浏览会更新时间）"""
    conn = get_db()
    cursor = conn.cursor()

    # 检查工具是否存在
    tool = cursor.execute("SELECT id FROM tools WHERE id = ?", (tool_id,)).fetchone()
    if not tool:
        conn.close()
        raise HTTPException(status_code=404, detail="Tool not found")

    # 检查是否已有浏览记录
    existing = cursor.execute("""
        SELECT id FROM browse_history WHERE user_id = ? AND tool_id = ?
    """, (current_user.user_id, tool_id)).fetchone()

    now = datetime.utcnow().isoformat()

    if existing:
        # 更新浏览时间
        cursor.execute("""
            UPDATE browse_history SET created_at = ? WHERE user_id = ? AND tool_id = ?
        """, (now, current_user.user_id, tool_id))
    else:
        # 新增浏览记录
        cursor.execute("""
            INSERT INTO browse_history (user_id, tool_id, created_at)
            VALUES (?, ?, ?)
        """, (current_user.user_id, tool_id, now))

    conn.commit()
    conn.close()

    return {"status": "success", "message": "Browse history recorded"}


@router.delete("/{history_id}")
async def delete_history(
    history_id: int,
    current_user: TokenData = Depends(get_current_user)
):
    """删除单条浏览历史"""
    conn = get_db()
    cursor = conn.cursor()

    # 检查记录是否存在且属于当前用户
    existing = cursor.execute("""
        SELECT id FROM browse_history WHERE id = ? AND user_id = ?
    """, (history_id, current_user.user_id)).fetchone()

    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="History record not found")

    # 删除记录
    cursor.execute("""
        DELETE FROM browse_history WHERE id = ? AND user_id = ?
    """, (history_id, current_user.user_id))

    conn.commit()
    conn.close()

    return {"status": "success", "message": "History record deleted"}


@router.delete("")
async def clear_history(current_user: TokenData = Depends(get_current_user)):
    """清空当前用户的所有浏览历史"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM browse_history WHERE user_id = ?
    """, (current_user.user_id,))

    conn.commit()
    conn.close()

    return {"status": "success", "message": "All history cleared"}
