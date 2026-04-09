"""CRUD operations for tools, users, categories, and vector search."""

import json
import sqlite3
from typing import Any, List, Optional, Tuple

import numpy as np
from sqlalchemy import and_, asc, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.tool import Category, Comment, Tool, ToolTranslation
from app.models.user import User
from app.schemas.schemas import ToolCreate, ToolUpdate


def _uses_sqlite_backend() -> bool:
    """Return True when the primary database backend is SQLite."""
    from app.db.database import DATABASE_URL

    return DATABASE_URL.lower().startswith("sqlite")


def get_locale_from_header(accept_language: Optional[str] = None) -> str:
    """Extract preferred locale from Accept-Language header."""
    if not accept_language:
        return "en"

    locales: List[str] = []
    for part in accept_language.split(","):
        lang = part.split(";")[0].strip().split("-")[0]
        locales.append(lang)

    supported = {"en", "zh", "ja", "ko"}
    for locale in locales:
        if locale in supported:
            return locale

    return "en"


def parse_tags(tags_str: Optional[str]) -> Optional[List[str]]:
    """Parse JSON tags."""
    if not tags_str:
        return None
    try:
        return json.loads(tags_str)
    except Exception:
        return None


def serialize_tags(tags: Optional[List[str]]) -> Optional[str]:
    """Serialize tags to JSON string."""
    if not tags:
        return None
    return json.dumps(tags, ensure_ascii=False)


class DuplicateToolError(Exception):
    """Raised when creating a tool with duplicated unique fields."""


class ToolCRUD:
    """Tool CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _is_github_repo_unique_violation(error: IntegrityError) -> bool:
        message = str(error).lower()
        return (
            "unique constraint failed: tools.github_repo" in message
            or (
                "duplicate key value violates unique constraint" in message
                and "github_repo" in message
            )
        )

    async def create(self, tool_data: ToolCreate, created_by: int) -> Tool:
        """Create tool and translations in a single transaction."""
        try:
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
                created_by=created_by,
            )

            self.db.add(tool)
            await self.db.flush()

            for translation_data in tool_data.translations:
                translation = ToolTranslation(
                    tool_id=tool.id,
                    locale=translation_data.locale,
                    name=translation_data.name,
                    description=translation_data.description,
                    tutorial_markdown=translation_data.tutorial_markdown,
                    installation_guide=translation_data.installation_guide,
                    tags=serialize_tags(translation_data.tags),
                )
                self.db.add(translation)

            await self.db.commit()
            await self.db.refresh(tool, ["translations"])
            return tool
        except IntegrityError as exc:
            await self.db.rollback()
            if self._is_github_repo_unique_violation(exc):
                raise DuplicateToolError(f"github_repo already exists: {tool_data.github_repo}") from exc
            raise
        except Exception:
            await self.db.rollback()
            raise

    async def update(self, tool_id: int, tool_data: ToolUpdate) -> Optional[Tool]:
        """Update tool and translations."""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return None

        update_dict = tool_data.model_dump(exclude={"translations"}, exclude_unset=True)
        for key, value in update_dict.items():
            if value is not None:
                setattr(tool, key, value)

        if tool_data.translations:
            for translation_data in tool_data.translations:
                if not translation_data.locale:
                    continue

                stmt = select(ToolTranslation).where(
                    and_(
                        ToolTranslation.tool_id == tool_id,
                        ToolTranslation.locale == translation_data.locale,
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
                    payload = translation_data.model_dump(exclude_unset=True)
                    if "tags" in payload and payload["tags"] is not None:
                        payload["tags"] = serialize_tags(payload["tags"])
                    translation = ToolTranslation(tool_id=tool_id, **payload)
                    self.db.add(translation)

        await self.db.commit()
        await self.db.refresh(tool)
        return tool

    async def delete(self, tool_id: int) -> bool:
        """Delete a tool by id."""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        tool = result.scalar_one_or_none()

        if not tool:
            return False

        await self.db.delete(tool)
        await self.db.commit()
        return True

    async def get_by_id(self, tool_id: int) -> Optional[Tool]:
        """Get a tool by id."""
        stmt = select(Tool).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_detail(self, tool_id: int, preferred_locales: Optional[List[str]] = None) -> Optional[Tool]:
        """Get tool details including translations."""
        stmt = select(Tool).options(selectinload(Tool.translations)).where(Tool.id == tool_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_tools(
        self,
        locale: str = "en",
        category_slug: Optional[str] = None,
        category_id: Optional[int] = None,
        sort: str = "created_at",
        order: str = "desc",
        page: int = 1,
        limit: int = 20,
        status: str = "approved",
        search: Optional[str] = None,
    ) -> Tuple[List[Tool], int]:
        """List tools with filtering, sorting and pagination."""
        query = select(Tool)

        if status != "all":
            query = query.where(Tool.status == status)

        if category_id:
            query = query.where(Tool.category_id == category_id)
        elif category_slug:
            stmt = select(Category.id).where(Category.slug == category_slug)
            result = await self.db.execute(stmt)
            cat_id = result.scalar_one_or_none()
            if cat_id:
                query = query.where(Tool.category_id == cat_id)

        if search:
            search_pattern = f"%{search}%"
            search_subquery = select(ToolTranslation.tool_id).where(
                and_(
                    ToolTranslation.locale == locale,
                    or_(
                        ToolTranslation.name.ilike(search_pattern),
                        ToolTranslation.description.ilike(search_pattern),
                        ToolTranslation.tags.ilike(search_pattern),
                    ),
                )
            )
            query = query.where(Tool.id.in_(search_subquery))

        sort_column = getattr(Tool, sort, Tool.created_at)
        if order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        result = await self.db.execute(query)
        tools = list(result.scalars().all())

        tool_ids = [t.id for t in tools]
        translations_map = {}
        if tool_ids:
            stmt = select(ToolTranslation).where(
                and_(
                    ToolTranslation.tool_id.in_(tool_ids),
                    ToolTranslation.locale == locale,
                )
            )
            result = await self.db.execute(stmt)
            for translation in result.scalars().all():
                translations_map[translation.tool_id] = translation

        for tool in tools:
            translation = translations_map.get(tool.id)
            if translation:
                tool._translation = translation

        return tools, total

    async def increment_view_count(self, tool_id: int) -> None:
        """Increment tool view count."""
        tool = await self.get_by_id(tool_id)
        if tool:
            tool.view_count += 1
            await self.db.commit()

    async def update_github_info(
        self,
        tool_id: int,
        stars: int,
        forks: int,
        version: Optional[str] = None,
        download_url: Optional[str] = None,
    ) -> None:
        """Update GitHub metadata fields for a tool."""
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
        """List approved tools with non-empty github_repo."""
        stmt = select(Tool).where(
            and_(
                Tool.github_repo.isnot(None),
                Tool.github_repo != "",
                Tool.status == "approved",
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class VectorSearch:
    """Vector search based on SQLite storage."""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            from app.core.config import settings

            db_path = settings.SQLite_DB_PATH

        self.db_path = str(db_path)
        self.embedding_dim = 1536

    def _get_connection(self) -> sqlite3.Connection:
        if not _uses_sqlite_backend():
            raise RuntimeError("VectorSearch is only available when using a SQLite backend.")

        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.enable_load_extension(True)
        try:
            conn.execute("SELECT load_extension('vec0')")
        except Exception:
            pass
        return conn

    def _parse_embedding(self, embedding_data: Any) -> Optional[np.ndarray]:
        if isinstance(embedding_data, str):
            return np.array(json.loads(embedding_data))
        if isinstance(embedding_data, (list, tuple)):
            return np.array(embedding_data)
        return None

    def search(self, query_embedding: List[float], top_k: int = 5, category_id: Optional[int] = None) -> List[dict]:
        if not _uses_sqlite_backend():
            return []

        conn = self._get_connection()
        try:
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

            rows = conn.execute(query).fetchall()

            query_vec = np.array(query_embedding)
            query_norm = np.linalg.norm(query_vec)

            results: List[dict] = []
            for row in rows:
                tool_id, embedding_data, tool_name, description, github_repo, github_stars, current_version = row
                stored_vec = self._parse_embedding(embedding_data)
                if stored_vec is None:
                    continue

                stored_norm = np.linalg.norm(stored_vec)
                if stored_norm == 0 or query_norm == 0:
                    similarity = 0.0
                else:
                    similarity = float(np.dot(query_vec, stored_vec) / (query_norm * stored_norm))

                results.append(
                    {
                        "tool_id": tool_id,
                        "tool_name": tool_name or "",
                        "description": description or "",
                        "github_repo": github_repo,
                        "github_stars": github_stars or 0,
                        "current_version": current_version,
                        "similarity_score": similarity,
                    }
                )

            results.sort(key=lambda x: x["similarity_score"], reverse=True)
            return results[:top_k]
        finally:
            conn.close()

    def add_embedding(self, tool_id: int, embedding: List[float]) -> None:
        if not _uses_sqlite_backend():
            return

        conn = self._get_connection()
        try:
            embedding_json = json.dumps(embedding)
            conn.execute(
                "INSERT OR REPLACE INTO tool_embeddings_vec (tool_id, embedding) VALUES (?, ?)",
                [tool_id, embedding_json],
            )
            conn.commit()
        finally:
            conn.close()

    def delete_embedding(self, tool_id: int) -> None:
        if not _uses_sqlite_backend():
            return

        conn = self._get_connection()
        try:
            conn.execute("DELETE FROM tool_embeddings_vec WHERE tool_id = ?", [tool_id])
            conn.commit()
        finally:
            conn.close()

    def is_vec_available(self) -> bool:
        if not _uses_sqlite_backend():
            return False

        conn = self._get_connection()
        try:
            conn.execute("SELECT vec_version()")
            return True
        except Exception:
            return False
        finally:
            conn.close()


class UserCRUD:
    """User CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: int) -> Optional[User]:
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, email: str, username: str, password_hash: str) -> User:
        user = User(email=email, username=username, password_hash=password_hash, role="user")
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user


class CategoryCRUD:
    """Category CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self) -> List[Tuple[Category, int]]:
        """Get all categories with tool counts, including tools in subcategories."""
        stmt = (
            select(Category, func.count(Tool.id).label("tool_count"))
            .outerjoin(Tool, and_(Tool.category_id == Category.id, Tool.status == "approved"))
            .group_by(Category.id)
            .order_by(Category.sort_order)
        )
        result = await self.db.execute(stmt)
        cat_rows = list(result.all())

        cat_map = {row[0].id: {"cat": row[0], "count": row[1], "parent_id": row[0].parent_id} for row in cat_rows}
        children_map = {}
        for cat_id, data in cat_map.items():
            pid = data["parent_id"]
            if pid:
                children_map.setdefault(pid, []).append(cat_id)

        def get_total_count(curr_id: int) -> int:
            total = cat_map[curr_id]["count"]
            for child_id in children_map.get(curr_id, []):
                total += get_total_count(child_id)
            return total

        final_list = []
        for row in cat_rows:
            cat_obj = row[0]
            cat_id = cat_obj.id
            final_list.append((cat_obj, get_total_count(cat_id)))
            
        return final_list

    async def get_by_slug(self, slug: str) -> Optional[Category]:
        stmt = select(Category).where(Category.slug == slug)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
