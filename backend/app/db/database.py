"""
数据库连接和会话管理
使用 SQLAlchemy 异步模式 + SQLite (支持 sqlite-vec)

====================================
SQLite-vec 安装指南
====================================

方法1: 使用 pip 安装预编译版本 (推荐)
--------------------------------------
pip install sqlite-vec

方法2: 从源码编译
--------------------------------------
git clone https:# github.com/asg017/sqlite-vec.git
cd sqlite-vec
make

方法3: 使用 Docker (如果已有 SQLite 容器)
--------------------------------------
# 将 vec0.so 挂载到容器中

方法4: 编译自定义 SQLite (高级用户)
--------------------------------------
下载 SQLite 源码并启用 extensions:
./configure --enable-load-extension
make
# 将生成的 .so 文件复制到系统路径

验证安装:
--------------------------------------
import sqlite3
conn = sqlite3.connect(':memory:')
conn.enable_load_extension(True)
conn.execute("SELECT load_extension('vec0')")  # 或 'vec0.dll' on Windows
print(conn.execute("SELECT vec_version()").fetchone())
"""

import sqlite3
import asyncio
from pathlib import Path
from typing import AsyncGenerator, Optional
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# 导入 Base (必须先定义，再导入模型)
from app.db.base import Base

from app.core.config import settings

# 导入所有模型，确保 Base.metadata 包含它们
from app.models.tool import Tool, ToolTranslation, Category, Comment, UITranslation, ToolUrlMapping
from app.models.user import User
from app.models.system import SystemSetting
from app.models.tool_submission import ToolSubmission


# 数据库文件路径
DB_PATH = Path(__file__).parent.parent.parent / "data" / "research_tools.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# =====================================================
# SQLite 连接配置
# =====================================================
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"
# 同步连接 (用于 sqlite-vec 操作)
SYNC_DATABASE_URL = f"sqlite:///{DB_PATH}"


# =====================================================
# 检查并加载 sqlite-vec 扩展
# =====================================================
def load_vec_extension(conn: sqlite3.Connection) -> bool:
    """
    尝试加载 sqlite-vec 扩展

    Returns:
        True if loaded successfully, False otherwise
    """
    try:
        conn.enable_load_extension(True)

        # 尝试不同的扩展名和路径
        extensions_to_try = [
            'vec0',
            'vec0.dll',
            'libvec0.so',
        ]

        # 添加 sqlite-vec 包的路径 (如果已安装)
        try:
            import sqlite_vec
            import os
            vec_dir = os.path.dirname(sqlite_vec.__file__)
            extensions_to_try.append(os.path.join(vec_dir, 'vec0.dll'))
            extensions_to_try.append(os.path.join(vec_dir, 'vec0'))
        except ImportError:
            pass

        for ext in extensions_to_try:
            try:
                conn.execute(f"SELECT load_extension('{ext}')")
                print(f"[OK] sqlite-vec loaded successfully (using {ext})")
                return True
            except Exception:
                continue

        print("[WARN] sqlite-vec not found, vector search will be disabled")
        return False

    except Exception as e:
        print(f"[WARN] Failed to load sqlite-vec: {e}")
        return False


# =====================================================
# SQLAlchemy 异步引擎
# =====================================================
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

engine = create_async_engine(
    DATABASE_URL,
    echo=settings.DEBUG,
    connect_args={
        "check_same_thread": False,  # 允许多线程访问
        "timeout": 30,
    },
    poolclass=StaticPool,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# =====================================================
# 数据库初始化
# =====================================================
async def init_db():
    """
    初始化数据库表和 sqlite-vec
    """
    # 使用同步引擎来创建表
    from sqlalchemy import create_engine
    sync_engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})

    # 创建表
    Base.metadata.create_all(sync_engine)

    # 使用同步连接来创建向量表
    sync_conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)

    # 加载 sqlite-vec 扩展
    load_vec_extension(sync_conn)

    # 初始化 sqlite-vec 向量表 (如果没有 vec0，则创建普通表)
    try:
        sync_conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS tool_embeddings_vec
            USING vec0(
                tool_id INTEGER PRIMARY KEY,
                embedding float[1536]
            )
        """)
    except Exception:
        # vec0 不可用，创建普通表作为后备
        sync_conn.execute("""
            CREATE TABLE IF NOT EXISTS tool_embeddings_vec (
                tool_id INTEGER PRIMARY KEY,
                embedding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    sync_conn.commit()
    sync_conn.close()
    sync_engine.dispose()

    print(f"[OK] Database initialized at: {DB_PATH}")


# =====================================================
# 依赖项
# =====================================================
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库会话的依赖项

    Usage:
        @app.get("/items")
        async def read_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


# =====================================================
# 同步数据库连接 (用于 sqlite-vec)
# =====================================================
def get_sync_db() -> sqlite3.Connection:
    """
    获取同步 SQLite 连接 (用于 sqlite-vec 操作)

    Note: 仅用于向量搜索,其他操作请使用 async get_db
    """
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.enable_load_extension(True)

    # 尝试加载扩展
    try:
        conn.execute("SELECT load_extension('vec0')")
    except Exception:
        pass

    return conn


__all__ = [
    "engine",
    "async_session_maker",
    "get_db",
    "get_sync_db",
    "init_db",
    "Base",
    "load_vec_extension",
]
