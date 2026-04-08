"""Database connection and session management."""

import sqlite3
from pathlib import Path
from typing import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base

# Ensure metadata is populated.
from app.models.tool import Tool, ToolTranslation, Category, Comment, UITranslation, ToolUrlMapping
from app.models.literature import LiteratureReference
from app.models.literature_ai_summary import LiteratureAISummary
from app.models.user import User
from app.models.system import SystemSetting
from app.models.tool_submission import ToolSubmission
from app.models.user_activity import BrowseHistory, UserFavorite


DB_PATH = Path(settings.SQLite_DB_PATH)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _is_sqlite_url(url: str) -> bool:
    return url.lower().startswith("sqlite")


DATABASE_URL = settings.DATABASE_URL.strip() if settings.DATABASE_URL else f"sqlite+aiosqlite:///{DB_PATH}"
SYNC_DATABASE_URL = f"sqlite:///{DB_PATH}" if _is_sqlite_url(DATABASE_URL) else ""


def load_vec_extension(conn: sqlite3.Connection) -> bool:
    """Try to load sqlite-vec extension for SQLite."""
    try:
        conn.enable_load_extension(True)
        extensions_to_try = ["vec0", "vec0.dll", "libvec0.so"]

        try:
            import os
            import sqlite_vec

            vec_dir = os.path.dirname(sqlite_vec.__file__)
            extensions_to_try.append(os.path.join(vec_dir, "vec0.dll"))
            extensions_to_try.append(os.path.join(vec_dir, "vec0"))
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


engine_kwargs = {"echo": settings.DEBUG}
if _is_sqlite_url(DATABASE_URL):
    engine_kwargs["connect_args"] = {
        "check_same_thread": False,
        "timeout": 30,
    }
    engine_kwargs["poolclass"] = StaticPool

engine = create_async_engine(DATABASE_URL, **engine_kwargs)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Initialize database tables for the active backend."""
    if not _is_sqlite_url(DATABASE_URL):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print(f"[OK] Database initialized via SQLAlchemy: {DATABASE_URL}")
        return

    sync_engine = create_engine(SYNC_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(sync_engine)

    sync_conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    load_vec_extension(sync_conn)

    try:
        sync_conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS tool_embeddings_vec
            USING vec0(
                tool_id INTEGER PRIMARY KEY,
                embedding float[1536]
            )
            """
        )
    except Exception:
        sync_conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tool_embeddings_vec (
                tool_id INTEGER PRIMARY KEY,
                embedding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

    sync_conn.commit()
    sync_conn.close()
    sync_engine.dispose()
    print(f"[OK] SQLite database initialized at: {DB_PATH}")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency provider for an async database session."""
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


def get_sync_db() -> sqlite3.Connection:
    """Get a sync SQLite connection (sqlite-vec operations only)."""
    if not _is_sqlite_url(DATABASE_URL):
        raise RuntimeError("get_sync_db() is only available for SQLite backends.")

    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.enable_load_extension(True)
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
    "DATABASE_URL",
    "DB_PATH",
]
