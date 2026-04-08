"""User browse history API."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, select

from app.core.security import TokenData, get_current_user
from app.db.database import async_session_maker
from app.models.tool import Tool, ToolTranslation
from app.models.user_activity import BrowseHistory

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=dict)
async def get_history(current_user: TokenData = Depends(get_current_user)):
    """Return browse history for the current user."""
    async with async_session_maker() as db:
        stmt = (
            select(BrowseHistory, Tool, ToolTranslation)
            .join(Tool, Tool.id == BrowseHistory.tool_id)
            .outerjoin(
                ToolTranslation,
                and_(ToolTranslation.tool_id == Tool.id, ToolTranslation.locale == "zh"),
            )
            .where(BrowseHistory.user_id == current_user.user_id)
            .order_by(BrowseHistory.created_at.desc())
            .limit(100)
        )
        rows = (await db.execute(stmt)).all()

    history = []
    for record, tool, translation in rows:
        history.append(
            {
                "id": record.id,
                "tool_id": record.tool_id,
                "user_id": record.user_id,
                "created_at": record.created_at.isoformat() if record.created_at else None,
                "tool": {
                    "id": tool.id,
                    "name": translation.name if translation else None,
                    "description": translation.description if translation else None,
                    "tags": translation.tags if translation else None,
                    "github_stars": tool.github_stars,
                    "current_version": tool.current_version,
                    "logo_url": tool.logo_url,
                    "github_repo": tool.github_repo,
                    "official_url": tool.official_url,
                },
            }
        )

    return {"history": history}


@router.post("/{tool_id}")
async def add_history(tool_id: int, current_user: TokenData = Depends(get_current_user)):
    """Record a browse history item for the current user."""
    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        stmt = select(BrowseHistory).where(
            BrowseHistory.user_id == current_user.user_id,
            BrowseHistory.tool_id == tool_id,
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()

        if existing:
            existing.created_at = datetime.utcnow()
        else:
            db.add(BrowseHistory(user_id=current_user.user_id, tool_id=tool_id))

        await db.commit()

    return {"status": "success", "message": "Browse history recorded"}


@router.delete("/{history_id}")
async def delete_history(history_id: int, current_user: TokenData = Depends(get_current_user)):
    """Delete a single browse history record."""
    async with async_session_maker() as db:
        stmt = select(BrowseHistory).where(
            BrowseHistory.id == history_id,
            BrowseHistory.user_id == current_user.user_id,
        )
        record = (await db.execute(stmt)).scalar_one_or_none()
        if not record:
            raise HTTPException(status_code=404, detail="History record not found")

        await db.delete(record)
        await db.commit()

    return {"status": "success", "message": "History record deleted"}


@router.delete("")
async def clear_history(current_user: TokenData = Depends(get_current_user)):
    """Clear all browse history for the current user."""
    async with async_session_maker() as db:
        stmt = select(BrowseHistory).where(BrowseHistory.user_id == current_user.user_id)
        records = (await db.execute(stmt)).scalars().all()
        for record in records:
            await db.delete(record)
        await db.commit()

    return {"status": "success", "message": "All history cleared"}
