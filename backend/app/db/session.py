"""
数据库会话管理 - SQLite 版本
"""
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine

from app.core.config import settings


# 确定数据库 URL
def get_database_url() -> str:
    """获取数据库 URL"""
    # 如果显式设置了 DATABASE_URL，使用它
    if settings.DATABASE_URL:
        return settings.DATABASE_URL

    # 否则使用 SQLite
    db_path = settings.SQLite_DB_PATH
    return f"sqlite+aiosqlite:///{db_path}"


# 创建异步引擎
engine = create_async_engine(
    get_database_url(),
    echo=settings.DEBUG,
    connect_args={
        "check_same_thread": False,  # 允许多线程访问
        "timeout": 30,
    },
    poolclass=StaticPool,
    future=True
)


# 创建同步引擎 (用于某些操作)
def get_sync_engine():
    """获取同步引擎"""
    db_path = settings.SQLite_DB_PATH
    return create_engine(
        f"sqlite:///{db_path}",
        connect_args={
            "check_same_thread": False,
            "timeout": 30,
        }
    )


# 创建会话工厂
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def get_db() -> AsyncSession:
    """
    获取数据库会话 (依赖项)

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


async def init_db():
    """初始化数据库"""
    from app.db.database import init_db as init_db_tables
    await init_db_tables()
