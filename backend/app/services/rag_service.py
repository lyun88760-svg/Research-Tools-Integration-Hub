"""
RAG (检索增强生成) 服务 - SQLite + sqlite-vec 版本
基于 LangChain 和 sqlite-vec 实现语义搜索
"""
import asyncio
from typing import List, Optional, Dict, Any, AsyncGenerator
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
import json
import numpy as np
from pathlib import Path

from app.core.config import settings


def _uses_sqlite_backend() -> bool:
    """Return True when the primary database is SQLite."""
    from app.db.database import DATABASE_URL

    return DATABASE_URL.lower().startswith("sqlite")


async def get_setting_from_db(key: str) -> Optional[str]:
    """从数据库获取设置值"""
    from app.db.database import async_session_maker
    from app.models.system import SystemSetting
    async with async_session_maker() as db:
        stmt = select(SystemSetting).where(SystemSetting.key == key)
        result = await db.execute(stmt)
        setting = result.scalar_one_or_none()
        return setting.value if setting else None


async def get_openai_config() -> tuple[str, str]:
    """获取 OpenAI 配置，优先从数据库读取"""
    # 优先从数据库获取
    api_key = await get_setting_from_db("OPENAI_API_KEY")
    api_base = await get_setting_from_db("OPENAI_API_BASE")

    # fallback 到环境变量
    if not api_key:
        api_key = settings.OPENAI_API_KEY
    if not api_base:
        api_base = settings.OPENAI_API_BASE

    return api_key, api_base


# =====================================================
# Pydantic 模型
# =====================================================
class SearchResult(BaseModel):
    tool_id: int
    tool_name: str
    tool_name_zh: Optional[str]
    description: str
    description_zh: Optional[str]
    category_name: str
    category_name_zh: str
    github_repo: Optional[str]
    github_stars: int
    current_version: Optional[str]
    similarity_score: float
    summary: str


class RecommendationRequest(BaseModel):
    query: str
    top_k: int = 5
    filters: Optional[Dict[str, Any]] = None


class RecommendationResponse(BaseModel):
    results: List[SearchResult]
    query: str
    total: int


# =====================================================
# SQLite 向量搜索类
# =====================================================
class SQLiteVectorSearch:
    """基于 sqlite-vec 的向量搜索"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            from app.core.config import settings
            db_path = settings.SQLite_DB_PATH
        self.db_path = str(db_path)
        self.embedding_dim = 1024  # embedding-2 is 1024 dims

    def _get_connection(self):
        """Return a SQLite connection for sqlite-vec operations."""
        if not _uses_sqlite_backend():
            raise RuntimeError("sqlite-vec search is only available when the application uses SQLite.")

        import sqlite3
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.enable_load_extension(True)

        # 尝试加载 vec0 扩展
        try:
            conn.execute("SELECT load_extension('vec0')")
        except Exception:
            pass

        return conn

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        category_id: int = None
    ) -> List[dict]:
        """
        使用 sqlite-vec 进行向量相似度搜索

        Args:
            query_embedding: 查询向量 (list of floats)
            top_k: 返回结果数量
            category_id: 可选分类过滤

        Returns:
            搜索结果列表
        """
        if not _uses_sqlite_backend():
            return []

        conn = self._get_connection()

        try:
            # 将查询向量转换为字符串格式供 sqlite-vec 使用
            embedding_json = json.dumps(query_embedding)

            # 构建 SQL 查询
            # sqlite-vec 使用距离函数: vec_distance_cosine, vec_distance_l2, vec_distance_l1
            sql = """
                SELECT
                    e.tool_id,
                    tt_en.name as tool_name,
                    tt_zh.name as tool_name_zh,
                    COALESCE(tt_en.description, '') as description,
                    tt_zh.description as description_zh,
                    COALESCE(c.name_en, '') as category_name,
                    COALESCE(c.name_zh, '') as category_name_zh,
                    t.github_repo,
                    t.github_stars,
                    t.current_version,
                    e.embedding,
                    tt_en.tutorial_markdown
                FROM tool_embeddings_vec e
                JOIN tools t ON e.tool_id = t.id
                LEFT JOIN tool_translations tt_en ON t.id = tt_en.tool_id AND tt_en.locale = 'en'
                LEFT JOIN tool_translations tt_zh ON t.id = tt_zh.tool_id AND tt_zh.locale = 'zh'
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.status = 'approved'
            """

            if category_id:
                sql += f" AND t.category_id = {category_id}"

            # 使用 sqlite-vec 的 vec_cosine_similarity 计算相似度
            # 然后排序取 top_k
            sql += f"""
                ORDER BY e.embedding LIKE ?
                LIMIT {top_k}
            """

            # 注意: sqlite-vec 的查询方式
            # 我们需要在 Python 中计算相似度，因为 sqlite-vec 的查询语法限制

            cursor = conn.execute("SELECT e.tool_id, e.embedding, tt_en.name, tt_zh.name, COALESCE(tt_en.description, ''), tt_zh.description, COALESCE(c.name_en, ''), COALESCE(c.name_zh, ''), t.github_repo, t.github_stars, t.current_version FROM tool_embeddings_vec e JOIN tools t ON e.tool_id = t.id LEFT JOIN tool_translations tt_en ON t.id = tt_en.tool_id AND tt_en.locale = 'en' LEFT JOIN tool_translations tt_zh ON t.id = tt_zh.tool_id AND tt_zh.locale = 'zh' LEFT JOIN categories c ON t.category_id = c.id WHERE t.status = 'approved'" + (f" AND t.category_id = {category_id}" if category_id else ""))

            results = []
            query_vec = np.array(query_embedding)
            query_norm = np.linalg.norm(query_vec)

            for row in cursor.fetchall():
                tool_id = row[0]
                embedding_str = row[1]

                # 解析存储的向量
                if embedding_str.startswith('['):
                    stored_vec = np.array(json.loads(embedding_str))
                else:
                    continue

                # 计算余弦相似度
                stored_norm = np.linalg.norm(stored_vec)
                if stored_norm == 0:
                    similarity = 0
                else:
                    similarity = np.dot(query_vec, stored_vec) / (query_norm * stored_norm)

                results.append({
                    'tool_id': tool_id,
                    'tool_name': row[2] or '',
                    'tool_name_zh': row[3],
                    'description': row[4],
                    'description_zh': row[5],
                    'category_name': row[6],
                    'category_name_zh': row[7],
                    'github_repo': row[8],
                    'github_stars': row[9] or 0,
                    'current_version': row[10],
                    'similarity_score': float(similarity)
                })

            # 按相似度排序
            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            return results[:top_k]

        finally:
            conn.close()

    def add_embedding(self, tool_id: int, embedding: List[float]):
        """添加或更新向量"""
        if not _uses_sqlite_backend():
            return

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
        if not _uses_sqlite_backend():
            return

        conn = self._get_connection()

        try:
            conn.execute(
                "DELETE FROM tool_embeddings_vec WHERE tool_id = ?",
                [tool_id]
            )
            conn.commit()
        finally:
            conn.close()


# =====================================================
# RAG 服务类
# =====================================================
class RAGService:
    """RAG 检索服务 - SQLite 版本"""

    def __init__(self):
        self.embedding_model = settings.EMBEDDING_MODEL
        self.vector_search = SQLiteVectorSearch()

    async def _get_openai_config(self) -> tuple[str, str]:
        """获取 OpenAI 配置，优先从数据库读取"""
        return await get_openai_config()

    async def _get_openai_embeddings(self):
        """获取 OpenAI Embeddings 实例"""
        api_key, api_base = await self._get_openai_config()
        if not api_key:
            raise ValueError("OpenAI API key not configured. Please set it in Admin > Settings > AI Settings")

        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=self.embedding_model,
            openai_api_key=api_key,
            openai_api_base=api_base
        )

    async def build_platform_knowledge(self, db: AsyncSession) -> str:
        """
        构建平台知识库上下文

        从数据库读取所有工具、分类和评分信息，
        构建供 LLM 使用的背景知识。
        """
        # 使用原生 SQL 避免循环导入
        from sqlalchemy import text

        # 获取所有分类
        categories_result = await db.execute(text("""
            SELECT id, name_en, name_zh FROM categories
        """))
        categories = categories_result.fetchall()
        category_map = {c.id: (c.name_en, c.name_zh) for c in categories}

        # 获取所有工具及其翻译和评分
        tools_result = await db.execute(text("""
            SELECT
                t.id,
                t.github_stars,
                t.current_version,
                t.rating_sum,
                t.rating_count,
                t.status,
                tt.name as name_en,
                tt.description as desc_en
            FROM tools t
            LEFT JOIN tool_translations tt ON t.id = tt.tool_id AND tt.locale = 'en'
            WHERE t.status = 'approved'
        """))
        tools_data = tools_result.fetchall()

        # 构建知识库文本
        knowledge_parts = ["# 科研工具平台知识库\n"]

        # 添加分类信息
        knowledge_parts.append("## 工具分类 (Categories):\n")
        for cat in categories:
            knowledge_parts.append(f"- {cat.name_en} / {cat.name_zh} (ID: {cat.id})")
        knowledge_parts.append("")

        # 添加工具列表
        knowledge_parts.append("## 工具列表 (Tools):\n")
        for tool in tools_data:
            if tool.rating_count and tool.rating_count > 0:
                avg_rating = tool.rating_sum / tool.rating_count
                rating = f"{avg_rating:.1f}/5 ({tool.rating_count} ratings)"
            else:
                rating = "No ratings yet"
            knowledge_parts.append(
                f"- **{tool.name_en or 'N/A'}** (ID: {tool.id}) | "
                f"{rating} | "
                f"GitHub Stars: {tool.github_stars or 0} | "
                f"版本: {tool.current_version or 'N/A'} | "
                f"描述: {tool.desc_en or 'N/A'}"
            )

        return "\n".join(knowledge_parts)

    async def search_tools(
        self,
        query: str,
        top_k: int = 5,
        category_id: Optional[int] = None,
        db: Optional[AsyncSession] = None
    ) -> List[SearchResult]:
        """
        语义搜索工具

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量
            category_id: 可选，限制在特定分类
            db: 数据库会话

        Returns:
            搜索结果列表
        """
        api_key, _ = await self._get_openai_config()
        if not api_key:
            # 无 API key 时使用关键词搜索
            return await self._fallback_search(query, top_k, category_id, db)

        try:
            # 1. 生成查询向量
            embeddings = await self._get_openai_embeddings()
            query_vector = embeddings.embed_query(query)

            # 2. 使用 sqlite-vec 进行向量搜索
            results = self.vector_search.search(
                query_vector,
                top_k,
                category_id
            )

            # 如果向量搜索没有结果，回退到关键词搜索
            if not results and db:
                return await self._fallback_search(query, top_k, category_id, db)

            # 转换为 SearchResult 对象
            return [
                SearchResult(
                    tool_id=r['tool_id'],
                    tool_name=r['tool_name'],
                    tool_name_zh=r.get('tool_name_zh'),
                    description=r.get('description', ''),
                    description_zh=r.get('description_zh'),
                    category_name=r.get('category_name', ''),
                    category_name_zh=r.get('category_name_zh', ''),
                    github_repo=r.get('github_repo'),
                    github_stars=r.get('github_stars', 0),
                    current_version=r.get('current_version'),
                    similarity_score=r.get('similarity_score', 0.0),
                    summary=r.get('description', '')
                )
                for r in results
            ]
        except Exception as e:
            print(f"RAG search error: {e}")
            # 回退到关键词搜索
            if db:
                return await self._fallback_search(query, top_k, category_id, db)
            return []

    async def _fallback_search(
        self,
        query: str,
        top_k: int,
        category_id: Optional[int] = None,
        db: Optional[AsyncSession] = None
    ) -> List[SearchResult]:
        """
        回退搜索: 使用关键词匹配 (SQLite 版本)
        """
        if not db:
            return []

        # 提取搜索关键词
        keywords = query.lower().split()

        # 构建模糊匹配查询 (使用参数化查询防止SQL注入)
        where_clauses = ["t.status = 'approved'"]
        params = {}

        for i, kw in enumerate(keywords):
            param_key = f"kw{i}"
            params[param_key] = f"%{kw}%"
            where_clauses.append(f"""
                (LOWER(tt_en.name) LIKE :{param_key}
                 OR LOWER(tt_en.description) LIKE :{param_key}
                 OR LOWER(tt_zh.name) LIKE :{param_key}
                 OR LOWER(tt_zh.description) LIKE :{param_key})
            """)

        if category_id:
            where_clauses.append("t.category_id = :category_id")
            params["category_id"] = category_id

        sql = f"""
            SELECT
                t.id as tool_id,
                COALESCE(tt_en.name, '') as tool_name,
                tt_zh.name as tool_name_zh,
                COALESCE(tt_en.description, '') as description,
                tt_zh.description as description_zh,
                COALESCE(c.name_en, '') as category_name,
                COALESCE(c.name_zh, '') as category_name_zh,
                t.github_repo,
                t.github_stars,
                t.current_version,
                0.0 as similarity_score,
                COALESCE(tt_en.description, '') as summary
            FROM tools t
            LEFT JOIN tool_translations tt_en ON t.id = tt_en.tool_id AND tt_en.locale = 'en'
            LEFT JOIN tool_translations tt_zh ON t.id = tt_zh.tool_id AND tt_zh.locale = 'zh'
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE {' AND '.join(where_clauses)}
            ORDER BY t.github_stars DESC
            LIMIT :limit
        """
        params["limit"] = top_k

        result = await db.execute(text(sql), params)
        rows = result.all()

        return [
            SearchResult(
                tool_id=row[0],
                tool_name=row[1],
                tool_name_zh=row[2],
                description=row[3] or "",
                description_zh=row[4],
                category_name=row[5] or "",
                category_name_zh=row[6] or "",
                github_repo=row[7],
                github_stars=row[8] or 0,
                current_version=row[9],
                similarity_score=row[10] or 0.0,
                summary=row[11] or ""
            )
            for row in rows
        ]

    async def generate_recommendation_text(
        self,
        query: str,
        tools: List[SearchResult],
        db: Optional[AsyncSession] = None
    ) -> str:
        """
        生成推荐文本
        """
        api_key, api_base = await self._get_openai_config()
        if not api_key:
            return self._generate_simple_recommendation(query, tools)

        try:
            import openai

            # 获取平台知识作为上下文
            platform_knowledge = ""
            if db:
                platform_knowledge = await self.build_platform_knowledge(db)

            # 构建搜索结果上下文
            results_context = "\n\n".join([
                f"- {t.tool_name}: {t.description}"
                for t in tools
            ])

            # 构建完整提示
            if platform_knowledge:
                prompt = f"""You are a helpful research tools recommendation assistant for a Chinese computer science research tools platform.

Here is the complete knowledge base of our platform:

{platform_knowledge}

---

Based on the user's request: "{query}"

The following tools from our collection are most relevant to this query:

{results_context}

Please provide a recommendation explanation in natural language. If the query is in Chinese, respond in Chinese. Highlight which tools best match the user's needs and explain why. Be specific about the use cases and strengths of each recommended tool."""
            else:
                prompt = f"""Based on the user's request: "{query}"

The following tools from our research tools collection are recommended:

{results_context}

Please provide a brief recommendation explanation in natural language, highlighting which tools best match the user's needs and why. Keep it concise (2-3 sentences)."""

            client = openai.AsyncOpenAI(api_key=api_key, base_url=api_base)
            response = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a helpful research tools recommendation assistant."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.7
            )

            return response.choices[0].message.content

        except Exception as e:
            print(f"LLM generation error: {e}")
            return self._generate_simple_recommendation(query, tools)

    def _generate_simple_recommendation(
        self,
        query: str,
        tools: List[SearchResult]
    ) -> str:
        """生成简单推荐文本 (无需 LLM)"""
        if not tools:
            return "No matching tools found for your query."

        top_tools = tools[:3]
        names = ", ".join([t.tool_name for t in top_tools])

        return f"Based on your search for '{query}', we recommend: {names}. These tools are highly rated and popular in the research community."

    async def stream_chat_response(
        self,
        query: str,
        tools: List[SearchResult]
    ):
        """
        流式生成聊天回复 (生成器)

        Yields:
            str: 逐字/逐句的回复内容
        """
        api_key, api_base = await self._get_openai_config()
        if not api_key or not tools:
            # 无 API key 或无工具时使用简单回复
            simple_response = self._generate_simple_recommendation(query, tools)
            for char in simple_response:
                yield char
                await asyncio.sleep(0.02)  # 打字机效果
            return

        try:
            import openai

            # 构建上下文
            context = "\n\n".join([
                f"- {t.tool_name}: {t.description}"
                for t in tools
            ])

            prompt = f"""Based on the user's request: "{query}"

The following tools from our research tools collection are recommended:

{context}

Please provide a brief recommendation explanation in natural language, highlighting which tools best match the user's needs and why. Keep it concise (2-3 sentences)."""

            client = openai.AsyncOpenAI(api_key=api_key, base_url=api_base)

            # 使用流式响应
            response = await client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a helpful research tools recommendation assistant."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.7,
                stream=True  # 启用流式
            )

            # 逐字 yield
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            print(f"LLM streaming error: {e}")
            # 回退到简单回复
            simple_response = self._generate_simple_recommendation(query, tools)
            for char in simple_response:
                yield char
                await asyncio.sleep(0.02)


# =====================================================
# 向量索引管理
# =====================================================
class VectorIndexManager:
    """向量索引管理器 - SQLite 版本"""

    def __init__(self):
        self.embedding_model = settings.EMBEDDING_MODEL
        self.vector_search = SQLiteVectorSearch()

    async def _get_openai_config(self) -> tuple[str, str]:
        """获取 OpenAI 配置，优先从数据库读取"""
        return await get_openai_config()

    async def create_tool_vector(
        self,
        tool_id: int,
        name: str,
        description: str,
        tags: List[str],
        db: AsyncSession
    ) -> bool:
        """
        为工具创建向量索引

        Args:
            tool_id: 工具ID
            name: 工具名称
            description: 工具描述
            tags: 工具标签
            db: 数据库会话

        Returns:
            是否成功
        """
        api_key, api_base = await self._get_openai_config()
        if not api_key:
            print("No OpenAI API key configured. Please set it in Admin > Settings > AI Settings")
            return False

        try:
            from langchain_openai import OpenAIEmbeddings

            # 构建文本表示
            text_representation = f"{name}. {description}. Tags: {', '.join(tags)}"

            # 生成 embedding
            embeddings = OpenAIEmbeddings(
                model=self.embedding_model,
                openai_api_key=api_key,
                openai_api_base=api_base
            )

            vector = embeddings.embed_query(text_representation)

            # 存储到 sqlite-vec
            self.vector_search.add_embedding(tool_id, vector)

            print(f"[OK] Created vector for tool {tool_id}")
            return True

        except Exception as e:
            print(f"Create vector error: {e}")
            return False

    async def batch_reindex_all(
        self,
        db: AsyncSession,
        batch_size: int = 50
    ) -> Dict[str, int]:
        """
        批量重新索引所有工具
        """
        success_count = 0
        error_count = 0

        # 获取所有工具及其翻译
        sql = """
            SELECT
                t.id,
                COALESCE(tt.name, '') as name,
                COALESCE(tt.description, '') as description,
                tt.tags
            FROM tools t
            LEFT JOIN LATERAL (
                SELECT name, description, tags
                FROM tool_translations
                WHERE tool_id = t.id AND locale = 'en'
                LIMIT 1
            ) tt ON true
            WHERE t.status = 'approved'
            ORDER BY t.id
        """

        result = await db.execute(text(sql))
        rows = result.all()

        for row in rows:
            try:
                tags = []
                if row[3]:
                    tags = json.loads(row[3]) if isinstance(row[3], str) else row[3]

                if row[1]:  # name
                    success = await self.create_tool_vector(
                        row[0],  # id
                        row[1],  # name
                        row[2],  # description
                        tags,
                        db
                    )
                    if success:
                        success_count += 1
                    else:
                        error_count += 1
            except Exception as e:
                print(f"Error indexing tool {row[0]}: {e}")
                error_count += 1

        return {
            "success": success_count,
            "errors": error_count,
            "total": success_count + error_count
        }


# =====================================================
# 简单缓存实现
# =====================================================
class SimpleCache:
    """简单的内存缓存 (带TTL过期)"""

    def __init__(self, ttl: int = 300):
        self.cache = {}  # {key: (value, timestamp)}
        self.ttl = ttl  # 秒

    def _make_key(self, query: str, filters: dict = None):
        key = query
        if filters:
            key += "_" + str(sorted(filters.items()))
        return key

    def _is_expired(self, timestamp: float) -> bool:
        import time
        return time.time() - timestamp > self.ttl

    async def get(self, query: str, filters: dict = None):
        key = self._make_key(query, filters)
        entry = self.cache.get(key)
        if entry is None:
            return None
        value, timestamp = entry
        if self._is_expired(timestamp):
            del self.cache[key]
            return None
        return value

    async def set(self, query: str, value, filters: dict = None):
        import time
        key = self._make_key(query, filters)
        self.cache[key] = (value, time.time())

    async def clear(self):
        self.cache = {}


# 全局缓存实例
recommendation_cache = SimpleCache(ttl=300)


# 全局实例
rag_service = RAGService()
vector_manager = VectorIndexManager()
