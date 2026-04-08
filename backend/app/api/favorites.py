"""User favorites API."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, select

from app.core.security import TokenData, get_current_user
from app.db.database import async_session_maker
from app.models.tool import Tool, ToolTranslation
from app.models.user_activity import UserFavorite

router = APIRouter(prefix="/api/favorites", tags=["favorites"])


@router.get("", response_model=dict)
async def get_favorites(current_user: TokenData = Depends(get_current_user)):
    """Return all favorites for the current user."""
    async with async_session_maker() as db:
        stmt = (
            select(UserFavorite, Tool, ToolTranslation)
            .join(Tool, Tool.id == UserFavorite.tool_id)
            .outerjoin(
                ToolTranslation,
                and_(ToolTranslation.tool_id == Tool.id, ToolTranslation.locale == "zh"),
            )
            .where(UserFavorite.user_id == current_user.user_id)
            .order_by(UserFavorite.created_at.desc())
        )
        rows = (await db.execute(stmt)).all()

    favorites = []
    for favorite, tool, translation in rows:
        favorites.append(
            {
                "id": favorite.id,
                "tool_id": favorite.tool_id,
                "created_at": favorite.created_at.isoformat() if favorite.created_at else None,
                "tool": {
                    "id": tool.id,
                    "name": translation.name if translation else None,
                    "description": translation.description if translation else None,
                    "tags": translation.tags if translation else None,
                    "github_stars": tool.github_stars,
                    "current_version": tool.current_version,
                    "logo_url": tool.logo_url,
                    "github_repo": tool.github_repo,
                },
            }
        )

    return {"favorites": favorites}


@router.post("/{tool_id}")
async def add_favorite(tool_id: int, current_user: TokenData = Depends(get_current_user)):
    """Add a tool to the current user's favorites."""
    async with async_session_maker() as db:
        tool = await db.get(Tool, tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        stmt = select(UserFavorite).where(
            UserFavorite.user_id == current_user.user_id,
            UserFavorite.tool_id == tool_id,
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing:
            return {"status": "success", "message": "Already favorited"}

        db.add(UserFavorite(user_id=current_user.user_id, tool_id=tool_id))
        await db.commit()

    return {"status": "success", "message": "Added to favorites"}


@router.delete("/{tool_id}")
async def remove_favorite(tool_id: int, current_user: TokenData = Depends(get_current_user)):
    """Remove a favorite for the current user."""
    async with async_session_maker() as db:
        stmt = select(UserFavorite).where(
            UserFavorite.user_id == current_user.user_id,
            UserFavorite.tool_id == tool_id,
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if not existing:
            raise HTTPException(status_code=404, detail="Favorite not found")

        await db.delete(existing)
        await db.commit()

    return {"status": "success", "message": "Removed from favorites"}


@router.get("/check/{tool_id}")
async def check_favorite(tool_id: int, current_user: TokenData = Depends(get_current_user)):
    """Check whether the user has favorited a tool."""
    async with async_session_maker() as db:
        stmt = select(UserFavorite.id).where(
            UserFavorite.user_id == current_user.user_id,
            UserFavorite.tool_id == tool_id,
        )
        favorite_id = (await db.execute(stmt)).scalar_one_or_none()

    return {"is_favorited": favorite_id is not None}
