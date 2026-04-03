"""
数据库迁移脚本
支持 SQLite (开发) 和 PostgreSQL (生产)

使用方式:
    python scripts/migrate_db.py [--env production|development]

生产环境会自动创建所有表和初始数据
"""

import argparse
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import text, inspect
from app.db.database import engine, async_session_maker, get_sync_db, DB_PATH
from app.db.base import Base
from app.core.config import settings


async def create_tables_postgres():
    """PostgreSQL: 创建所有表"""
    from app.models.tool import Tool, ToolTranslation, Category, Comment, UITranslation, ToolUrlMapping
    from app.models.user import User
    from app.models.system import SystemSetting
    from app.models.tool_submission import ToolSubmission

    async with engine.begin() as conn:
        print("[1/3] 创建数据库表...")
        await conn.run_sync(Base.metadata.create_all)
        print("      表创建完成 ✓")

        print("[2/3] 创建扩展 (uuid-ossp, vector)...")
        try:
            await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
            print("      uuid-ossp 扩展 ✓")
        except Exception as e:
            print(f"      uuid-ossp 扩展跳过: {e}")

        try:
            await conn.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            print("      vector 扩展 ✓")
        except Exception as e:
            print(f"      vector 扩展跳过: {e}")

        print("[3/3] 初始化向量表 (pgvector)...")
        try:
            await conn.execute(text("""
                CREATE TABLE IF NOT EXISTS tool_vectors (
                    id SERIAL PRIMARY KEY,
                    tool_id INTEGER REFERENCES tools(id) ON DELETE CASCADE,
                    vector vector(1536),
                    summary_text TEXT,
                    embedding_model VARCHAR(50) DEFAULT 'text-embedding-ada-002',
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(tool_id)
                )
            """))
            # 创建 HNSW 索引
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tool_vectors_hnsw
                ON tool_vectors USING hnsw (vector vector_cosine_ops)
            """))
            print("      pgvector 向量表 ✓")
        except Exception as e:
            print(f"      向量表跳过: {e}")

    print("\n✅ PostgreSQL 迁移完成!")


def create_tables_sqlite():
    """SQLite: 创建所有表 (开发环境)"""
    import sqlite3

    from app.db.base import Base
    from app.models.tool import Tool, ToolTranslation, Category, Comment, UITranslation, ToolUrlMapping
    from app.models.user import User
    from app.models.system import SystemSetting
    from app.models.tool_submission import ToolSubmission

    print(f"[1/3] 初始化 SQLite 数据库: {DB_PATH}")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 使用同步引擎创建表
    from sqlalchemy import create_engine
    sync_engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()
    print("      表创建完成 ✓")

    print("[2/3] 检查 sqlite-vec 扩展...")
    conn = get_sync_db()
    conn.execute("SELECT load_extension('vec0')")
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS tool_embeddings_vec
            USING vec0(tool_id INTEGER PRIMARY KEY, embedding float[1536])
        """)
        print("      sqlite-vec 向量表 ✓")
    except Exception:
        print("      sqlite-vec 不可用，跳过向量表")
        # 创建普通后备表
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tool_embeddings_vec (
                tool_id INTEGER PRIMARY KEY,
                embedding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    conn.commit()
    conn.close()

    print("[3/3] 插入初始数据...")
    insert_default_data_sqlite()

    print("\n✅ SQLite 迁移完成!")


def insert_default_data_sqlite():
    """SQLite: 插入初始数据"""
    import sqlite3

    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    cursor = conn.cursor()

    # 检查是否已有数据
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] > 0:
        print("      已有数据，跳过初始数据插入")
        conn.close()
        return

    # 插入默认分类
    categories = [
        (None, 'Systems', '系统', 'systems', 'server', 1),
        (None, 'Programming Languages', '编程语言', 'programming-languages', 'code', 2),
        (None, 'AI & Machine Learning', '人工智能与机器学习', 'ai-ml', 'brain', 3),
        (None, 'Security', '安全', 'security', 'shield', 4),
        (None, 'DevOps', 'DevOps', 'devops', 'deploy', 5),
        (None, 'Data Science', '数据科学', 'data-science', 'database', 6),
    ]
    cursor.executemany(
        "INSERT INTO categories (parent_id, name_en, name_zh, slug, icon, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
        categories
    )
    print("      分类数据 ✓")

    # 插入管理员账户 (密码: admin123)
    # bcrypt hash for 'admin123'
    admin_password = '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzpLhJ3K7i'
    cursor.execute("""
        INSERT OR IGNORE INTO users (email, username, password_hash, role)
        VALUES ('admin@research-tools.dev', 'admin', ?, 'admin')
    """, (admin_password,))
    print("      管理员账户 (admin@research-tools.dev / admin123) ✓")

    conn.commit()
    conn.close()


async def check_database_connection():
    """检查数据库连接"""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False


def detect_environment() -> str:
    """检测当前环境"""
    db_url = settings.DATABASE_URL or str(DB_PATH)

    if "postgresql" in db_url.lower() or "postgres" in db_url.lower():
        return "production"
    elif "sqlite" in db_url.lower():
        return "development"
    else:
        # 默认根据 DATABASE_URL 判断
        if "prod" in db_url.lower():
            return "production"
        return "development"


async def run_migration(env: str = None):
    """运行数据库迁移"""
    print("=" * 50)
    print("  科研助手-工具集成平台 - 数据库迁移")
    print("=" * 50)

    if env is None:
        env = detect_environment()

    print(f"\n📦 运行环境: {env}")
    print(f"   数据库: {settings.DATABASE_URL or DB_PATH}")

    if not await check_database_connection():
        print("\n❌ 无法连接到数据库，请检查配置")
        sys.exit(1)

    print()

    if env == "production":
        await create_tables_postgres()
    else:
        create_tables_sqlite()

    print("\n" + "=" * 50)
    print("  迁移完成!")
    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(description="数据库迁移脚本")
    parser.add_argument(
        "--env",
        choices=["production", "development"],
        default=None,
        help="环境类型 (默认自动检测)"
    )
    args = parser.parse_args()

    asyncio.run(run_migration(args.env))


if __name__ == "__main__":
    main()
