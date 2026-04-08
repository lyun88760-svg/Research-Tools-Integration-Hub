"""
Embedding 服务
将文本转化为向量并存储到 sqlite-vec
"""

import json
import sqlite3
import numpy as np
from typing import List, Optional
from pathlib import Path
import asyncio


def _uses_sqlite_backend() -> bool:
    """Return True when the application is using SQLite as the primary database."""
    from app.db.database import DATABASE_URL

    return DATABASE_URL.lower().startswith("sqlite")


def get_openai_config_sync() -> tuple[str, str]:
    """Read OpenAI settings from the active SQLite database when available."""
    from app.core.config import settings

    if not _uses_sqlite_backend():
        return settings.OPENAI_API_KEY or "", settings.OPENAI_API_BASE or ""

    try:
        from app.db.database import DB_PATH

        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()

        cursor.execute("SELECT value FROM system_settings WHERE key = 'OPENAI_API_KEY'")
        row = cursor.fetchone()
        api_key = row[0] if row else None

        cursor.execute("SELECT value FROM system_settings WHERE key = 'OPENAI_API_BASE'")
        row = cursor.fetchone()
        api_base = row[0] if row else None
        conn.close()

        if not api_key:
            api_key = settings.OPENAI_API_KEY
        if not api_base:
            api_base = settings.OPENAI_API_BASE

        return api_key or "", api_base or ""
    except Exception:
        return settings.OPENAI_API_KEY or "", settings.OPENAI_API_BASE or ""


class EmbeddingService:
    """
    向量嵌入服务

    使用 OpenAI API 生成文本嵌入并存储到 sqlite-vec
    """

    def __init__(self, db_path: str = None):
        if db_path is None:
            from app.core.config import settings
            db_path = settings.SQLite_DB_PATH
        self.db_path = str(db_path)
        self.embedding_dim = 1024  # embedding-2 is 1024 dims

    def _get_connection(self) -> sqlite3.Connection:
        """Return a sqlite connection for sqlite-vec operations."""
        if not _uses_sqlite_backend():
            raise RuntimeError("sqlite-vec is only available when the application uses a SQLite backend.")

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

    def create_embedding(self, text: str) -> Optional[List[float]]:
        """
        创建文本嵌入 (同步版本 - 仅用于非异步上下文)

        使用 OpenAI API (如果配置了)
        注意: 在异步上下文中请使用 create_embedding_async

        Args:
            text: 输入文本

        Returns:
            向量列表 or None
        """
        try:
            import random
            api_key, api_base = get_openai_config_sync()
            from app.core.config import settings

            if not api_key:
                print("[WARN] OpenAI API key not configured, using random embedding")
                # 降级方案: 返回随机向量
                return [random.random() for _ in range(self.embedding_dim)]

            # 检查是否已有事件循环运行
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # 在已有事件循环的上下文中，使用随机向量作为降级方案
                    # 正确做法是调用 create_embedding_async
                    print("[WARN] Nested event loop detected, using random embedding")
                    return [random.random() for _ in range(self.embedding_dim)]
            except RuntimeError:
                pass  # 没有事件循环，正常执行

            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=api_key, base_url=api_base)

            # 使用 asyncio.run() 创建新事件循环 (仅在没有运行中循环时有效)
            response = asyncio.run(
                client.embeddings.create(
                    model=settings.EMBEDDING_MODEL,
                    input=text
                )
            )

            return response.data[0].embedding

        except Exception as e:
            print(f"[WARN] Failed to create embedding: {e}")
            return None

    async def create_embedding_async(self, text: str) -> Optional[List[float]]:
        """
        异步创建文本嵌入
        """
        try:
            api_key, api_base = get_openai_config_sync()
            from app.core.config import settings
            from openai import AsyncOpenAI

            if not api_key:
                import random
                return [random.random() for _ in range(self.embedding_dim)]

            client = AsyncOpenAI(api_key=api_key, base_url=api_base)

            response = await client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=text
            )

            return response.data[0].embedding

        except Exception as e:
            print(f"[WARN] Failed to create embedding: {e}")
            return None

    def index_tool(self, tool_id: int, name: str, description: str, tags: List[str] = None):
        """
        为工具创建向量索引

        Args:
            tool_id: 工具 ID
            name: 工具名称
            description: 工具描述
            tags: 工具标签
        """
        if not _uses_sqlite_backend():
            return False

        # 构建文本表示
        text_parts = [name, description]
        if tags:
            text_parts.extend(tags)
        text = ". ".join(text_parts)

        # 创建嵌入
        embedding = self.create_embedding(text)
        if not embedding:
            return False

        # 存储到 sqlite-vec (JSON 格式)
        conn = self._get_connection()
        try:
            embedding_json = json.dumps(embedding)
            conn.execute(
                "INSERT OR REPLACE INTO tool_embeddings_vec (tool_id, embedding) VALUES (?, ?)",
                [tool_id, embedding_json]
            )
            conn.commit()
            print(f"[OK] Indexed tool {tool_id}: {name}")
            return True

        except Exception as e:
            print(f"[WARN] Failed to index tool {tool_id}: {e}")
            return False

        finally:
            conn.close()

    def search(
        self,
        query: str,
        top_k: int = 5,
        category_id: int = None
    ) -> List[dict]:
        """
        向量语义搜索 - sqlite-vec 版本

        Args:
            query: 查询文本
            top_k: 返回数量
            category_id: 分类过滤

        Returns:
            搜索结果
        """
        if not _uses_sqlite_backend():
            return []

        # 创建查询向量
        embedding = self.create_embedding(query)
        if not embedding:
            return []

        conn = self._get_connection()
        try:
            # 获取所有向量化工具
            sql = """
                SELECT
                    e.tool_id,
                    e.embedding,
                    tt.name as tool_name,
                    tt.description,
                    t.current_version,
                    t.github_stars,
                    t.github_repo
                FROM tool_embeddings_vec e
                JOIN tools t ON e.tool_id = t.id
                LEFT JOIN tool_translations tt ON t.id = tt.tool_id AND tt.locale = 'en'
                WHERE t.status = 'approved'
            """

            if category_id:
                sql += f" AND t.category_id = {category_id}"

            cursor = conn.execute(sql)
            rows = cursor.fetchall()

            # 计算余弦相似度
            query_vec = np.array(embedding)
            query_norm = np.linalg.norm(query_vec)

            results = []
            for row in rows:
                tool_id, embedding_data, tool_name, description, current_version, github_stars, github_repo = row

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
                    'github_repo': github_repo,
                    'tool_name': tool_name or '',
                    'description': description or '',
                    'current_version': current_version,
                    'github_stars': github_stars or 0,
                    'similarity_score': float(similarity)
                })

            # 按相似度排序并返回 top_k
            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            return results[:top_k]

        finally:
            conn.close()

    def delete_tool_embedding(self, tool_id: int):
        """删除工具向量"""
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

    def is_available(self) -> bool:
        """检查 sqlite-vec 是否可用"""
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


# 全局实例
embedding_service = EmbeddingService()
