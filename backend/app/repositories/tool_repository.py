"""
工具Repository
提供工具相关的数据访问操作
"""

from typing import List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy import select, and_, or_, desc, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.repositories.base import BaseRepository
from app.models.tool import Tool, ToolTranslation, Category
from app.models.user import User


class ToolRepository(BaseRepository[Tool]):
    """工具Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(Tool, db)

    async def get_with_translations(
        self,
        tool_id: int,
        locales: Optional[List[str]] = None
    ) -> Optional[Tool]:
        """
        获取工具及其翻译

        Args:
            tool_id: 工具ID
            locales: 需要加载的语言列表

        Returns:
            工具实例或None
        """
        stmt = (
            select(Tool)
            .where(Tool.id == tool_id)
        )
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if tool and locales:
            # 预加载翻译
            trans_stmt = (
                select(ToolTranslation)
                .where(
                    and_(
                        ToolTranslation.tool_id == tool_id,
                        ToolTranslation.locale.in_(locales)
                    )
                )
            )
            trans_result = await self.db.execute(trans_stmt)
            tool.translations = list(trans_result.scalars().all())

        return tool

    async def search_by_name(
        self,
        keyword: str,
        locale: str = "en",
        limit: int = 20
    ) -> List[Tool]:
        """
        按名称搜索工具

        Args:
            keyword: 搜索关键词
            locale: 语言
            limit: 返回数量

        Returns:
            工具列表
        """
        # 获取翻译
        subquery = (
            select(ToolTranslation.tool_id)
            .where(
                and_(
                    ToolTranslation.locale == locale,
                    ToolTranslation.name.contains(keyword)
                )
            )
            .limit(limit * 2)  # 获取更多以便过滤
        )

        tool_ids = [row[0] for row in (await self.db.execute(subquery)).all()]

        if not tool_ids:
            return []

        # 获取工具
        stmt = (
            select(Tool)
            .where(
                and_(
                    Tool.id.in_(tool_ids),
                    Tool.status == "approved"
                )
            )
            .order_by(desc(Tool.github_stars))
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_category(
        self,
        category_id: int,
        skip: int = 0,
        limit: int = 20,
        sort_by: str = "created_at",
        order: str = "desc"
    ) -> Tuple[List[Tool], int]:
        """
        获取分类下的工具

        Args:
            category_id: 分类ID
            skip: 跳过记录数
            limit: 返回记录数
            sort_by: 排序字段
            order: 排序方向

        Returns:
            (工具列表, 总数)
        """
        # 构建查询
        stmt = (
            select(Tool)
            .where(Tool.category_id == category_id)
        )

        # 添加排序
        sort_field = getattr(Tool, sort_by, Tool.created_at)
        if order.lower() == "desc":
            stmt = stmt.order_by(desc(sort_field))
        else:
            stmt = stmt.order_by(sort_field)

        # 计数查询
        count_stmt = select(func.count(Tool.id)).where(Tool.category_id == category_id)

        # 执行查询
        data_result = await self.db.execute(stmt.offset(skip).limit(limit))
        count_result = await self.db.execute(count_stmt)

        tools = list(data_result.scalars().all())
        total = count_result.scalar()

        return tools, total

    async def get_featured_tools(
        self,
        limit: int = 10
    ) -> List[Tool]:
        """
        获取精选工具

        Args:
            limit: 返回数量

        Returns:
            工具列表
        """
        stmt = (
            select(Tool)
            .where(
                and_(
                    Tool.is_featured == True,
                    Tool.status == "approved"
                )
            )
            .order_by(desc(Tool.view_count))
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_verified_tools(
        self,
        limit: int = 20
    ) -> List[Tool]:
        """
        获取已验证的工具

        Args:
            limit: 返回数量

        Returns:
            工具列表
        """
        stmt = (
            select(Tool)
            .where(
                and_(
                    Tool.is_verified == True,
                    Tool.status == "approved"
                )
            )
            .order_by(desc(Tool.github_stars))
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_trending_tools(
        self,
        days: int = 7,
        limit: int = 20
    ) -> List[Tool]:
        """
        获取热门工具（基于浏览量）

        Args:
            days: 统计天数
            limit: 返回数量

        Returns:
            工具列表
        """
        # 简化版：按浏览量排序
        # 实际项目中可以使用Redis中的热度数据
        stmt = (
            select(Tool)
            .where(Tool.status == "approved")
            .order_by(desc(Tool.view_count))
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_github_repo(
        self,
        github_repo: str
    ) -> Optional[Tool]:
        """
        根据GitHub仓库获取工具

        Args:
            github_repo: GitHub仓库路径（如 "tensorflow/tensorflow"）

        Returns:
            工具实例或None
        """
        return await self.get_by_field("github_repo", github_repo)

    async def update_view_count(
        self,
        tool_id: int,
        increment: int = 1
    ) -> bool:
        """
        增加工具浏览量

        Args:
            tool_id: 工具ID
            increment: 增加量

        Returns:
            是否成功
        """
        stmt = (
            update(Tool)
            .where(Tool.id == tool_id)
            .values(view_count=Tool.view_count + increment)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def update_rating(
        self,
        tool_id: int,
        new_rating: int,
        old_rating: Optional[int] = None
    ) -> bool:
        """
        更新工具评分

        Args:
            tool_id: 工具ID
            new_rating: 新评分
            old_rating: 旧评分（更新时）

        Returns:
            是否成功
        """
        tool = await self.get(tool_id)
        if not tool:
            return False

        # 更新评分统计
        if old_rating is not None:
            # 更新评分
            tool.rating_sum = tool.rating_sum - old_rating + new_rating
        else:
            # 新增评分
            tool.rating_sum = tool.rating_sum + new_rating
            tool.rating_count = tool.rating_count + 1

        self.db.add(tool)
        await self.db.flush()
        return True

    async def get_top_by_stars(
        self,
        category_id: Optional[int] = None,
        limit: int = 20
    ) -> List[Tool]:
        """
        获取Stars最多的工具

        Args:
            category_id: 分类ID（可选）
            limit: 返回数量

        Returns:
            工具列表
        """
        stmt = (
            select(Tool)
            .where(Tool.status == "approved")
        )

        if category_id:
            stmt = stmt.where(Tool.category_id == category_id)

        stmt = stmt.order_by(desc(Tool.github_stars)).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_top_by_rating(
        self,
        min_ratings: int = 5,
        category_id: Optional[int] = None,
        limit: int = 20
    ) -> List[Tool]:
        """
        获取评分最高的工具

        Args:
            min_ratings: 最少评价数
            category_id: 分类ID（可选）
            limit: 返回数量

        Returns:
            工具列表
        """
        stmt = (
            select(Tool)
            .where(
                and_(
                    Tool.status == "approved",
                    Tool.rating_count >= min_ratings
                )
            )
        )

        if category_id:
            stmt = stmt.where(Tool.category_id == category_id)

        # 按平均评分排序（需要计算）
        # rating_count > 0 保证除数不为零
        stmt = stmt.where(Tool.rating_count > 0).order_by(
            desc(Tool.rating_sum / Tool.rating_count)
        ).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_recently_added(
        self,
        days: int = 30,
        limit: int = 20
    ) -> List[Tool]:
        """
        获取最近添加的工具

        Args:
            days: 天数
            limit: 返回数量

        Returns:
            工具列表
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        stmt = (
            select(Tool)
            .where(
                and_(
                    Tool.status == "approved",
                    Tool.created_at >= cutoff_date
                )
            )
            .order_by(desc(Tool.created_at))
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def search_full_text(
        self,
        query: str,
        locale: str = "en",
        category_id: Optional[int] = None,
        limit: int = 20
    ) -> List[Tool]:
        """
        全文搜索工具

        Args:
            query: 搜索查询
            locale: 语言
            category_id: 分类ID（可选）
            limit: 返回数量

        Returns:
            工具列表
        """
        # 搜索翻译表
        subquery = (
            select(ToolTranslation.tool_id)
            .where(
                and_(
                    ToolTranslation.locale == locale,
                    or_(
                        ToolTranslation.name.contains(query),
                        ToolTranslation.description.contains(query),
                        ToolTranslation.tags.contains(query)
                    )
                )
            )
        )

        tool_ids = [row[0] for row in (await self.db.execute(subquery)).all()]

        if not tool_ids:
            return []

        # 获取工具
        stmt = select(Tool).where(Tool.id.in_(tool_ids))

        if category_id:
            stmt = stmt.where(Tool.category_id == category_id)

        stmt = stmt.where(Tool.status == "approved")
        stmt = stmt.order_by(desc(Tool.github_stars)).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def increment_download_count(self, tool_id: int) -> bool:
        """
        增加工具下载量

        Args:
            tool_id: 工具ID

        Returns:
            是否成功
        """
        stmt = (
            update(Tool)
            .where(Tool.id == tool_id)
            .values(download_count=Tool.download_count + 1)
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0
