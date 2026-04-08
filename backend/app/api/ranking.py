"""
排行榜API
提供工具评分排行榜、下载量排行榜等
"""

from fastapi import APIRouter, Depends
from typing import List, Optional
from pydantic import BaseModel

from app.db.database import async_session_maker
from app.crud.crud import ToolCRUD
from app.services.redis_service import redis_service


router = APIRouter(prefix="/api/ranking", tags=["Ranking"])
router_aliases = APIRouter(prefix="/api/rankings", tags=["Ranking"])


class RankingItem(BaseModel):
    """排行榜项"""
    id: int
    name: str
    name_zh: Optional[str]
    description: Optional[str]
    logo_url: Optional[str]
    github_stars: int
    view_count: int
    download_count: int
    rating_avg: float
    rating_count: int
    github_repo: Optional[str]
    programming_language: Optional[str]
    category_id: Optional[int]


class RankingResponse(BaseModel):
    """排行榜响应"""
    items: List[RankingItem]
    total: int
    ranking_type: str


@router.get("/stars", response_model=RankingResponse)
async def get_stars_ranking(
    limit: int = 20,
    category_id: Optional[int] = None
):
    """
    GitHub Stars排行榜
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tools, total = await crud.list_tools(
            locale="en",
            category_id=category_id,
            sort="github_stars",
            order="desc",
            page=1,
            limit=limit,
            status="approved"
        )

        ranking_items = []
        for tool in tools:
            translation = getattr(tool, '_translation', None)
            ranking_items.append(RankingItem(
                id=tool.id,
                name=translation.name if translation else f"Tool {tool.id}",
                name_zh=None,
                description=translation.description if translation else None,
                logo_url=tool.logo_url,
                github_stars=tool.github_stars,
                view_count=tool.view_count,
                download_count=tool.download_count,
                rating_avg=tool.rating_avg,
                rating_count=tool.rating_count,
                github_repo=tool.github_repo,
                programming_language=tool.programming_language,
                category_id=tool.category_id
            ))

        return RankingResponse(
            items=ranking_items,
            total=total,
            ranking_type="stars"
        )


@router.get("/rating", response_model=RankingResponse)
async def get_rating_ranking(
    limit: int = 20,
    category_id: Optional[int] = None,
    min_ratings: int = 5  # 最少评价数量
):
    """
    评分排行榜（按平均评分，最少评价数限制）
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        # rating_avg is a computed property, not a DB column
        # Sort by rating_sum (real column) in DB, then re-sort by rating_avg in Python
        tools, total = await crud.list_tools(
            locale="en",
            category_id=category_id,
            sort="rating_sum",
            order="desc",
            page=1,
            limit=200,  # get enough to filter
            status="approved"
        )

        # 过滤评价数不足的工具，然后按 rating_avg 排序
        filtered_tools = [
            tool for tool in tools
            if tool.rating_count >= min_ratings
        ]
        filtered_tools.sort(key=lambda t: t.rating_avg, reverse=True)
        filtered_tools = filtered_tools[:limit]

        ranking_items = []
        for tool in filtered_tools:
            translation = getattr(tool, '_translation', None)
            ranking_items.append(RankingItem(
                id=tool.id,
                name=translation.name if translation else f"Tool {tool.id}",
                name_zh=None,
                description=translation.description if translation else None,
                logo_url=tool.logo_url,
                github_stars=tool.github_stars,
                view_count=tool.view_count,
                download_count=tool.download_count,
                rating_avg=tool.rating_avg,
                rating_count=tool.rating_count,
                github_repo=tool.github_repo,
                programming_language=tool.programming_language,
                category_id=tool.category_id
            ))

        return RankingResponse(
            items=ranking_items,
            total=len(filtered_tools),
            ranking_type="rating"
        )


@router.get("/downloads", response_model=RankingResponse)
async def get_downloads_ranking(
    limit: int = 20,
    category_id: Optional[int] = None
):
    """
    下载量排行榜
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tools, total = await crud.list_tools(
            locale="en",
            category_id=category_id,
            sort="download_count",
            order="desc",
            page=1,
            limit=limit,
            status="approved"
        )

        ranking_items = []
        for tool in tools:
            translation = getattr(tool, '_translation', None)
            ranking_items.append(RankingItem(
                id=tool.id,
                name=translation.name if translation else f"Tool {tool.id}",
                name_zh=None,
                description=translation.description if translation else None,
                logo_url=tool.logo_url,
                github_stars=tool.github_stars,
                view_count=tool.view_count,
                download_count=tool.download_count,
                rating_avg=tool.rating_avg,
                rating_count=tool.rating_count,
                github_repo=tool.github_repo,
                programming_language=tool.programming_language,
                category_id=tool.category_id
            ))

        return RankingResponse(
            items=ranking_items,
            total=total,
            ranking_type="downloads"
        )


@router.get("/views", response_model=RankingResponse)
async def get_views_ranking(
    limit: int = 20,
    category_id: Optional[int] = None
):
    """
    浏览量排行榜
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tools, total = await crud.list_tools(
            locale="en",
            category_id=category_id,
            sort="view_count",
            order="desc",
            page=1,
            limit=limit,
            status="approved"
        )

        ranking_items = []
        for tool in tools:
            translation = getattr(tool, '_translation', None)
            ranking_items.append(RankingItem(
                id=tool.id,
                name=translation.name if translation else f"Tool {tool.id}",
                name_zh=None,
                description=translation.description if translation else None,
                logo_url=tool.logo_url,
                github_stars=tool.github_stars,
                view_count=tool.view_count,
                download_count=tool.download_count,
                rating_avg=tool.rating_avg,
                rating_count=tool.rating_count,
                github_repo=tool.github_repo,
                programming_language=tool.programming_language,
                category_id=tool.category_id
            ))

        return RankingResponse(
            items=ranking_items,
            total=total,
            ranking_type="views"
        )


@router.get("/hot", response_model=RankingResponse)
async def get_hot_ranking(
    limit: int = 20,
    days: int = 7,
    category_id: Optional[int] = None
):
    """
    热门工具排行榜（基于访问统计）

    Args:
        limit: 返回数量
        days: 统计天数 (7, 30)
        category_id: 分类ID（可选）
    """
    # 先尝试从Redis获取热门工具
    hot_tool_ids = await redis_service.get_hot_tools(limit=limit * 2, days=days)

    # 如果Redis有数据，按热门顺序获取工具详情
    if hot_tool_ids:
        async with async_session_maker() as db:
            crud = ToolCRUD(db)

            ranking_items = []
            for tool_id in hot_tool_ids:
                if category_id:
                    # 检查分类是否匹配
                    tool = await crud.get_by_id(tool_id)
                    if not tool or tool.category_id != category_id:
                        continue
                else:
                    tool = await crud.get_by_id(tool_id)

                if not tool or tool.status != "approved":
                    continue

                # 获取翻译
                translation = None
                for trans in tool.translations:
                    if trans.locale == "en":
                        translation = trans
                        break

                ranking_items.append(RankingItem(
                    id=tool.id,
                    name=translation.name if translation else f"Tool {tool.id}",
                    name_zh=None,
                    description=translation.description if translation else None,
                    logo_url=tool.logo_url,
                    github_stars=tool.github_stars,
                    view_count=tool.view_count,
                    download_count=tool.download_count,
                    rating_avg=tool.rating_avg,
                    rating_count=tool.rating_count,
                    github_repo=tool.github_repo,
                    programming_language=tool.programming_language,
                    category_id=tool.category_id
                ))

                if len(ranking_items) >= limit:
                    break

            return RankingResponse(
                items=ranking_items,
                total=len(ranking_items),
                ranking_type=f"hot_{days}d"
            )

    # 回退方案：使用浏览量排序
    return await get_views_ranking(limit=limit, category_id=category_id)


@router.get("/comprehensive", response_model=RankingResponse)
async def get_comprehensive_ranking(
    limit: int = 20,
    category_id: Optional[int] = None
):
    """
    综合排行榜（综合考虑stars、rating、views、downloads）
    """
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        # 获取所有工具
        tools, total = await crud.list_tools(
            locale="en",
            category_id=category_id,
            page=1,
            limit=1000,  # 获取足够多的数据以便计算
            status="approved"
        )

        # 计算综合得分
        scored_tools = []
        for tool in tools:
            # 综合得分公式：标准化后加权求和
            # Stars权重: 0.3
            # Rating权重: 0.3
            # Views权重: 0.2
            # Downloads权重: 0.2

            # 避免除零
            max_stars = max([t.github_stars for t in tools]) if tools else 1
            max_views = max([t.view_count for t in tools]) if tools else 1
            max_downloads = max([t.download_count for t in tools]) if tools else 1

            # 标准化
            normalized_stars = (tool.github_stars / max_stars) if max_stars > 0 else 0
            normalized_rating = tool.rating_avg / 5.0  # 评分满分5分
            normalized_views = (tool.view_count / max_views) if max_views > 0 else 0
            normalized_downloads = (tool.download_count / max_downloads) if max_downloads > 0 else 0

            # 计算综合得分
            score = (
                normalized_stars * 0.3 +
                normalized_rating * 0.3 +
                normalized_views * 0.2 +
                normalized_downloads * 0.2
            )

            scored_tools.append((tool, score))

        # 按综合得分排序
        scored_tools.sort(key=lambda x: x[1], reverse=True)

        # 取前N个
        ranking_items = []
        for tool, score in scored_tools[:limit]:
            translation = getattr(tool, '_translation', None)
            ranking_items.append(RankingItem(
                id=tool.id,
                name=translation.name if translation else f"Tool {tool.id}",
                name_zh=None,
                description=translation.description if translation else None,
                logo_url=tool.logo_url,
                github_stars=tool.github_stars,
                view_count=tool.view_count,
                download_count=tool.download_count,
                rating_avg=tool.rating_avg,
                rating_count=tool.rating_count,
                github_repo=tool.github_repo,
                programming_language=tool.programming_language,
                category_id=tool.category_id
            ))

        return RankingResponse(
            items=ranking_items,
            total=len(ranking_items),
            ranking_type="comprehensive"
        )


# Alias all routes for /api/rankings/* backward compatibility
router_aliases.get("/stars", response_model=RankingResponse)(get_stars_ranking)
router_aliases.get("/rating", response_model=RankingResponse)(get_rating_ranking)
router_aliases.get("/downloads", response_model=RankingResponse)(get_downloads_ranking)
router_aliases.get("/views", response_model=RankingResponse)(get_views_ranking)
router_aliases.get("/hot", response_model=RankingResponse)(get_hot_ranking)
router_aliases.get("/comprehensive", response_model=RankingResponse)(get_comprehensive_ranking)
