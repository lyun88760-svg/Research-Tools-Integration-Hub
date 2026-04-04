"""
CRUD 操作
数据库读写逻辑
"""

import json
import sqlite3
from typing import Optional, List, Tuple, Any
from sqlalchemy import select, func, desc, asc, and_, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tool import Tool, ToolTranslation, Category, Comment
from app.models.user import User
from app.schemas.schemas import (
    ToolCreate,
    ToolUpdate,
    ToolTranslationCreate,
    ToolTranslationUpdate,
)


# =====================================================
# 辅助函数
# =====================================================
def get_locale_from_header(accept_language: Optional[str] = None) -> str:
    """从 Accept-Language header 提取首选语言"""
    if not accept_language:
        return "en"

    locales = []
    for part in accept_language.split(","):
        lang = part.split(";")[0].strip().split("-")[0]
        locales.append(lang)

    supported = {"en", "zh", "ja", "ko"}
    for locale in locales:
        if locale in supported:
            return locale

    return "en"


def parse_tags(tags_str: Optional[str]) -> Optional[List[str]]:
    """解析 JSON 标签字符串"""
    if not tags_str:
        return None
    try:
        return json.loads(tags_str)
    except:
        return None


def serialize_tags(tags: Optional[List[str]]) -> Optional[str]:
    """序列化标签为 JSON 字符串"""
    if not tags:
        return None
    return json.dumps(tags, ensure_ascii=False)


# =====================================================
# 工具 CRUD
# =====================================================
class ToolCRUD:
    """工具 CRUD 操作"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, tool_data: ToolCreate, created_by: int) -> Tool:
        """创建工具 (同时创建翻译)"""
        # 创建工具记录
        tool = Tool(
            category_id=tool_data.category_id,
            github_repo=tool_data.github_repo,
            official_url=tool_data.official_url,
            download_url=tool_data.download_url,
            logo_url=tool_data.logo_url,
            programming_language=tool_data.programming_language,
            license=tool_data.license,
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
                tags=serialize_tags(translation_data.tags)
            )
            self.db.add(translation)

        await self.db.commit()
        await self.db.refresh(tool)

        return tool

    async def update(self, tool_id: int, tool_data: ToolUpdate) -> Optional[Tool]:
        """更新工具"""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return None

        # 更新元数据
        update_dict = tool_data.model_dump(exclude={"translations"}, exclude_unset=True)
        for key, value in update_dict.items():
            if value is not None:
                setattr(tool, key, value)

        # 更新翻译
        if tool_data.translations:
            for translation_data in tool_data.translations:
                if translation_data.locale:
                    stmt = select(ToolTranslation).where(
                        and_(
                            ToolTranslation.tool_id == tool_id,
                            ToolTranslation.locale == translation_data.locale
                        )
                    )
                    result = await self.db.execute(stmt)
                    translation = result.scalar_one_or_none()

                    if translation:
                        update_t = translation_data.model_dump(exclude_unset=True)
                        for key, value in update_t.items():
                            if value is not None:
                                setattr(translation, key, value)
                    else:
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

    async def get_by_id(self, tool_id: int) -> Optional[Tool]:
        """获取工具"""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_detail(
        self,
        tool_id: int,
        preferred_locales: List[str] = None
    ) -> Optional[Tool]:
        """获取工具详情 (含翻译)"""
        if preferred_locales is None:
            preferred_locales = ["en", "zh"]

        # Eagerly load tool with translations using selectinload
        stmt = (
            select(Tool)
            .options(selectinload(Tool.translations))
            .where(Tool.id == tool_id)
        )
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return None

        return tool

    async def list_tools(
        self,
        locale: str = "en",
        category_slug: str = None,
        category_id: int = None,
        sort: str = "created_at",
        order: str = "desc",
        page: int = 1,
        limit: int = 20,
        status: str = "approved",
        search: str = None
    ) -> Tuple[List[Tool], int]:
        """获取工具列表"""
        # 构建查询
        query = select(Tool)

        # 状态过滤
        if status != "all":
            query = query.where(Tool.status == status)

        # 分类过滤
        if category_id:
            query = query.where(Tool.category_id == category_id)
        elif category_slug:
            stmt = select(Category.id).where(Category.slug == category_slug)
            result = await self.db.execute(stmt)
            cat_id = result.scalar_one_or_none()
            if cat_id:
                query = query.where(Tool.category_id == cat_id)

        # 搜索过滤（通过翻译表关联搜索）
        if search:
            search_pattern = f"%{search}%"
            # 子查询：搜索翻译表中的 name 或 description
            search_subquery = select(ToolTranslation.tool_id).where(
                and_(
                    ToolTranslation.locale == locale,
                    or_(
                        ToolTranslation.name.ilike(search_pattern),
                        ToolTranslation.description.ilike(search_pattern),
                        ToolTranslation.tags.ilike(search_pattern)
                    )
                )
            )
            query = query.where(Tool.id.in_(search_subquery))

        # 排序
        sort_column = getattr(Tool, sort, Tool.created_at)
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
        translations_map = {}

        if tool_ids:
            stmt = select(ToolTranslation).where(
                and_(
                    ToolTranslation.tool_id.in_(tool_ids),
                    ToolTranslation.locale == locale
                )
            )
            result = await self.db.execute(stmt)
            for t in result.scalars():
                translations_map[t.tool_id] = t

        # 附加翻译到工具对象
        for tool in tools:
            translation = translations_map.get(tool.id)
            if translation:
                tool._translation = translation  # 临时存储

        return tools, total

    async def increment_view_count(self, tool_id: int):
        """增加点击量"""
        tool = await self.get_by_id(tool_id)
        if tool:
            tool.view_count += 1
            await self.db.commit()

    async def update_github_info(
        self,
        tool_id: int,
        stars: int,
        forks: int,
        version: str = None,
        download_url: str = None
    ):
        """更新 GitHub 信息"""
        tool = await self.get_by_id(tool_id)
        if tool:
            tool.github_stars = stars
            tool.github_forks = forks
            if version:
                tool.current_version = version
            if download_url:
                tool.download_url = download_url
            await self.db.commit()

    async def get_all_github_tools(self) -> List[Tool]:
        """获取所有 GitHub 工具"""
        stmt = select(Tool).where(
            and_(
                Tool.github_repo.isnot(None),
                Tool.github_repo != "",
                Tool.status == "approved"
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()


# =====================================================
# 向量搜索 (使用 sqlite-vec)
# =====================================================
import json
import numpy as np


class VectorSearch:
    """向量搜索操作 - SQLite + sqlite-vec 版本"""

    def __init__(self, db_path: str = None):
        """初始化向量搜索器"""
        if db_path is None:
            from app.core.config import settings
            db_path = settings.SQLite_DB_PATH

        self.db_path = str(db_path)
        self.embedding_dim = 1536  # OpenAI ada-002

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.enable_load_extension(True)
        try:
            conn.execute("SELECT load_extension('vec0')")
        except Exception:
            pass
        return conn

    def _parse_embedding(self, embedding_data) -> np.ndarray:
        """解析存储的向量数据"""
        if isinstance(embedding_data, str):
            return np.array(json.loads(embedding_data))
        elif isinstance(embedding_data, (list, tuple)):
            return np.array(embedding_data)
        elif embedding_data is None:
            return None
        return None

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        category_id: int = None
    ) -> List[dict]:
        """
        向量相似度搜索 - 使用 sqlite-vec

        注意: sqlite-vec 将向量存储为 JSON 字符串
        我们在 Python 中计算余弦相似度

        Args:
            query_embedding: 查询向量
            top_k: 返回数量
            category_id: 可选分类过滤

        Returns:
            搜索结果列表
        """
        conn = self._get_connection()

        try:
            # 构建查询获取所有向量化工具
            query = """
                SELECT
                    e.tool_id,
                    e.embedding,
                    tt.name as tool_name,
                    tt.description,
                    t.github_repo,
                    t.github_stars,
                    t.current_version
                FROM tool_embeddings_vec e
                JOIN tools t ON e.tool_id = t.id
                LEFT JOIN tool_translations tt ON t.id = tt.tool_id AND tt.locale = 'en'
                WHERE t.status = 'approved'
            """

            if category_id:
                query += f" AND t.category_id = {category_id}"

            cursor = conn.execute(query)
            rows = cursor.fetchall()

            # 计算余弦相似度
            query_vec = np.array(query_embedding)
            query_norm = np.linalg.norm(query_vec)

            results = []
            for row in rows:
                tool_id, embedding_data, tool_name, description, github_repo, github_stars, current_version = row

                stored_vec = self._parse_embedding(embedding_data)
                if stored_vec is None:
                    continue

                stored_norm = np.linalg.norm(stored_vec)
                if stored_norm == 0:
                    similarity = 0
                else:
                    similarity = np.dot(query_vec, stored_vec) / (query_norm * stored_norm)

                results.append({
                    'tool_id': tool_id,
                    'tool_name': tool_name or '',
                    'description': description or '',
                    'github_repo': github_repo,
                    'github_stars': github_stars or 0,
                    'current_version': current_version,
                    'similarity_score': float(similarity)
                })

            # 按相似度排序并返回 top_k
            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            return results[:top_k]

        finally:
            conn.close()

    def add_embedding(self, tool_id: int, embedding: List[float]):
        """添加向量 - sqlite-vec 版本"""
        conn = self._get_connection()

        try:
            # 将向量转换为 JSON 字符串存储
            embedding_json = json.dumps(embedding)

            conn.execute(
                "INSERT OR REPLACE INTO tool_embeddings_vec (tool_id, embedding) VALUES (?, ?)",
                [tool_id, embedding_json]
            )
            conn.commit()
        finally:
            conn.close()

    def delete_embedding(self, tool_id: int):
        """删除向量"""
        conn = self._get_connection()

        try:
            conn.execute(
                "DELETE FROM tool_embeddings_vec WHERE tool_id = ?",
                [tool_id]
            )
            conn.commit()
        finally:
            conn.close()

    def is_vec_available(self) -> bool:
        """检查 sqlite-vec 是否可用"""
        conn = self._get_connection()
        try:
            conn.execute("SELECT vec_version()")
            return True
        except Exception:
            return False
        finally:
            conn.close()


# =====================================================
# 用户 CRUD
# =====================================================
class UserCRUD:
    """用户 CRUD 操作"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> Optional[User]:
        """通过邮箱获取用户"""
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> Optional[User]:
        """通过 ID 获取用户"""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, email: str, username: str, password_hash: str) -> User:
        """创建用户"""
        user = User(
            email=email,
            username=username,
            password_hash=password_hash,
            role="user"
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user


# =====================================================
# 分类 CRUD
# =====================================================
class CategoryCRUD:
    """分类 CRUD 操作"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self) -> List[Category]:
        """获取所有分类"""
        stmt = select(Category).order_by(Category.sort_order)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_by_slug(self, slug: str) -> Optional[Category]:
        """通过 slug 获取分类"""
        stmt = select(Category).where(Category.slug == slug)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
