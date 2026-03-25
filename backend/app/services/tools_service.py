"""
工具服务层
处理工具的 CRUD 业务逻辑
"""
from typing import Optional, List, Tuple
from sqlalchemy import select, func, desc, asc, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tool import Tool, ToolTranslation, Category
from app.schemas.tool import (
    ToolCreate,
    ToolUpdate,
    ToolListItem,
    ToolDetailResponse,
    ToolTranslationCreate,
    ToolTranslationUpdate,
)


class ToolService:
    """工具服务"""

    def __init__(self, db: AsyncSession = None):
        self.db = db

    async def create(
        self,
        tool_data: ToolCreate,
        created_by: int
    ) -> Tool:
        """
        创建工具 (管理员)

        同时创建工具元数据和翻译
        """
        # 创建工具记录
        tool = Tool(
            category_id=tool_data.category_id,
            github_repo=tool_data.github_repo,
            official_url=tool_data.official_url,
            download_url=tool_data.download_url,
            logo_url=tool_data.logo_url,
            license=tool_data.license,
            programming_language=tool_data.programming_language,
            is_featured=tool_data.is_featured,
            status=tool_data.status,
            created_by=created_by
        )

        self.db.add(tool)
        await self.db.flush()  # 获取 tool.id

        # 创建翻译记录
        for translation_data in tool_data.translations:
            translation = ToolTranslation(
                tool_id=tool.id,
                locale=translation_data.locale,
                name=translation_data.name,
                description=translation_data.description,
                tutorial_markdown=translation_data.tutorial_markdown,
                installation_guide=translation_data.installation_guide,
                tags=translation_data.tags
            )
            self.db.add(translation)

        await self.db.commit()
        await self.db.refresh(tool)

        return tool

    async def update(
        self,
        tool_id: int,
        tool_data: ToolUpdate
    ) -> Optional[Tool]:
        """
        更新工具
        """
        # 查询工具
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return None

        # 更新元数据
        update_data = tool_data.model_dump(exclude={"translations"}, exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(tool, key, value)

        # 更新翻译
        if tool_data.translations:
            for translation_data in tool_data.translations:
                if translation_data.locale:
                    # 查找现有翻译
                    stmt = select(ToolTranslation).where(
                        and_(
                            ToolTranslation.tool_id == tool_id,
                            ToolTranslation.locale == translation_data.locale
                        )
                    )
                    result = await self.db.execute(stmt)
                    translation = result.scalar_one_or_none()

                    if translation:
                        # 更新现有翻译
                        update_dict = translation_data.model_dump(exclude_unset=True)
                        for key, value in update_dict.items():
                            if value is not None:
                                setattr(translation, key, value)
                    else:
                        # 创建新翻译
                        translation = ToolTranslation(
                            tool_id=tool_id,
                            locale=translation_data.locale,
                            **translation_data.model_dump(exclude_unset=True)
                        )
                        self.db.add(translation)

        await self.db.commit()
        await self.db.refresh(tool)

        return tool

    async def delete(self, tool_id: int) -> bool:
        """删除工具"""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return False

        await self.db.delete(tool)
        await self.db.commit()

        return True

    async def get_by_id(
        self,
        tool_id: int,
        locale: str = "en"
    ) -> Optional[Tuple[Tool, Optional[ToolTranslation]]]:
        """
        获取工具详情

        Returns:
            (Tool, Translation) 元组
        """
        # 查询工具
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return None

        # 查询翻译
        stmt = select(ToolTranslation).where(
            and_(
                ToolTranslation.tool_id == tool_id,
                ToolTranslation.locale == locale
            )
        )
        result = await self.db.execute(stmt)
        translation = result.scalar_one_or_none()

        return (tool, translation)

    async def get_detail(
        self,
        tool_id: int,
        preferred_locales: List[str] = None
    ) -> Optional[ToolDetailResponse]:
        """
        获取工具完整详情 (包含所有翻译)
        """
        if preferred_locales is None:
            preferred_locales = ["en", "zh"]

        tool = await self.get_by_id(tool_id)
        if not tool:
            return None

        tool_obj, _ = tool

        # 获取所有翻译
        stmt = select(ToolTranslation).where(
            ToolTranslation.tool_id == tool_id
        )
        result = await self.db.execute(stmt)
        translations = result.scalars().all()

        # 构建响应
        response_data = {
            "id": tool_obj.id,
            "category_id": tool_obj.category_id,
            "github_repo": tool_obj.github_repo,
            "official_url": tool_obj.official_url,
            "download_url": tool_obj.download_url,
            "logo_url": tool_obj.logo_url,
            "license": tool_obj.license,
            "programming_language": tool_obj.programming_language,
            "current_version": tool_obj.current_version,
            "github_stars": tool_obj.github_stars,
            "github_forks": tool_obj.github_forks,
            "github_watchers": tool_obj.github_watchers,
            "download_count": tool_obj.download_count,
            "view_count": tool_obj.view_count,
            "rating_count": tool_obj.rating_count,
            "rating_sum": tool_obj.rating_sum,
            "is_featured": tool_obj.is_featured,
            "is_verified": tool_obj.is_verified,
            "status": tool_obj.status,
            "created_by": tool_obj.created_by,
            "approved_by": tool_obj.approved_by,
            "created_at": tool_obj.created_at,
            "updated_at": tool_obj.updated_at,
            "translations": translations
        }

        # 提取各语言字段
        for t in translations:
            if t.locale == "zh":
                response_data["name_zh"] = t.name
                response_data["description_zh"] = t.description
                response_data["tutorial_markdown_zh"] = t.tutorial_markdown
                response_data["installation_guide_zh"] = t.installation_guide
                response_data["tags_zh"] = t.tags
            elif t.locale == "en":
                response_data["name_en"] = t.name
                response_data["description_en"] = t.description
                response_data["tutorial_markdown_en"] = t.tutorial_markdown
                response_data["installation_guide_en"] = t.installation_guide
                response_data["tags_en"] = t.tags

        return ToolDetailResponse(**response_data)

    async def list_tools(
        self,
        locale: str = "en",
        category_slug: str = None,
        category_id: int = None,
        sort: str = "created_at",
        order: str = "desc",
        page: int = 1,
        limit: int = 20,
        status: str = "approved"
    ) -> Tuple[List[ToolListItem], int]:
        """
        获取工具列表

        Args:
            locale: 语言代码
            category_slug: 分类slug
            category_id: 分类ID
            sort: 排序字段
            order: 排序方向
            page: 页码
            limit: 每页数量
            status: 状态过滤

        Returns:
            (工具列表, 总数)
        """
        # 构建查询
        query = select(Tool)

        # 状态过滤
        if status != "all":
            query = query.where(Tool.status == status)

        # 分类过滤
        if category_id:
            query = query.where(Tool.category_id == category_id)
        elif category_slug:
            # 通过 slug 查找 category_id
            stmt = select(Category.id).where(Category.slug == category_slug)
            result = await self.db.execute(stmt)
            cat_id = result.scalar_one_or_none()
            if cat_id:
                query = query.where(Tool.category_id == cat_id)

        # 排序
        sort_column = getattr(Tool, sort, Tool.created_at)
        if sort == "rating_avg":
            # 特殊处理: 按评分排序需要计算
            sort_column = func.nullif(Tool.rating_sum / nullif(Tool.rating_count, 0), 0)

        if order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # 统计总数
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # 分页
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        # 执行查询
        result = await self.db.execute(query)
        tools = result.scalars().all()

        # 获取翻译
        tool_ids = [t.id for t in tools]
        translations_zh = {}
        translations_en = {}

        if tool_ids:
            # 获取中文翻译
            stmt = select(ToolTranslation).where(
                and_(
                    ToolTranslation.tool_id.in_(tool_ids),
                    ToolTranslation.locale == "zh"
                )
            )
            result = await self.db.execute(stmt)
            for t in result.scalars():
                translations_zh[t.tool_id] = t

            # 获取英文翻译
            stmt = select(ToolTranslation).where(
                and_(
                    ToolTranslation.tool_id.in_(tool_ids),
                    ToolTranslation.locale == "en"
                )
            )
            result = await self.db.execute(stmt)
            for t in result.scalars():
                translations_en[t.tool_id] = t

        # 构建响应列表
        tool_list = []
        for tool in tools:
            zh = translations_zh.get(tool.id)
            en = translations_en.get(tool.id)

            # 使用当前语言作为主名称
            current_translation = zh if locale == "zh" else en

            tool_list.append(ToolListItem(
                id=tool.id,
                category_id=tool.category_id,
                github_repo=tool.github_repo,
                logo_url=tool.logo_url,
                programming_language=tool.programming_language,
                current_version=tool.current_version,
                github_stars=tool.github_stars,
                github_forks=tool.github_forks,
                view_count=tool.view_count,
                rating_count=tool.rating_count,
                rating_sum=tool.rating_sum,
                is_featured=tool.is_featured,
                is_verified=tool.is_verified,
                status=tool.status,
                created_at=tool.created_at,
                updated_at=tool.updated_at,
                name=current_translation.name if current_translation else f"Tool {tool.id}",
                name_zh=zh.name if zh else None,
                name_en=en.name if en else None,
                description=current_translation.description if current_translation else None,
                description_zh=zh.description if zh else None,
                description_en=en.description if en else None,
                tags=current_translation.tags if current_translation else None
            ))

        return tool_list, total

    async def increment_view_count(self, tool_id: int) -> None:
        """增加点击量"""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if tool:
            tool.view_count += 1
            await self.db.commit()

    async def get_all_github_tools(self) -> List[Tool]:
        """获取所有 GitHub 仓库工具 (用于爬虫)"""
        stmt = select(Tool).where(
            and_(
                Tool.github_repo.isnot(None),
                Tool.github_repo != "",
                Tool.status == "approved"
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def update_github_info(
        self,
        tool_id: int,
        stars: int,
        forks: int,
        version: str = None,
        download_url: str = None
    ) -> None:
        """更新 GitHub 信息"""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if tool:
            tool.github_stars = stars
            tool.github_forks = forks
            if version:
                tool.current_version = version
            if download_url:
                tool.download_url = download_url
            await self.db.commit()


# =====================================================
# 辅助函数
# =====================================================
def get_locale_from_accept_language(accept_language: str = None) -> str:
    """
    从 Accept-Language header 提取首选语言

    Args:
        accept_language: Accept-Language header 值

    Returns:
        语言代码 (en, zh, ja, ko)
    """
    if not accept_language:
        return "en"

    # 解析 Accept-Language
    locales = []
    for part in accept_language.split(","):
        lang = part.split(";")[0].strip().split("-")[0]
        locales.append(lang)

    # 优先使用支持的语言
    supported = {"en", "zh", "ja", "ko"}
    for locale in locales:
        if locale in supported:
            return locale

    return "en"
