"""
数据库优化脚本
添加必要的数据库索引以提升查询性能
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "research_tools.db"


def add_indexes(conn: sqlite3.Connection):
    """添加索引"""

    indexes = [
        # 工具表索引
        ("idx_tools_status", "tools", "status"),
        ("idx_tools_category", "tools", "category_id"),
        ("idx_tools_github_repo", "tools", "github_repo"),
        ("idx_tools_created_at", "tools", "created_at"),
        ("idx_tools_updated_at", "tools", "updated_at"),
        ("idx_tools_is_featured", "tools", "is_featured"),
        ("idx_tools_is_verified", "tools", "is_verified"),

        # 工具统计相关索引
        ("idx_tools_github_stars", "tools", "github_stars"),
        ("idx_tools_view_count", "tools", "view_count"),
        ("idx_tools_download_count", "tools", "download_count"),
        ("idx_tools_rating_count", "tools", "rating_count"),

        # 工具翻译表索引
        ("idx_tool_translations_tool_id", "tool_translations", "tool_id"),
        ("idx_tool_translations_locale", "tool_translations", "locale"),
        ("idx_tool_translations_tool_locale", "tool_translations", "(tool_id, locale)"),

        # 用户表索引
        ("idx_users_email", "users", "email"),
        ("idx_users_username", "users", "username"),
        ("idx_users_role", "users", "role"),
        ("idx_users_is_active", "users", "is_active"),

        # 评论表索引
        ("idx_comments_tool_id", "comments", "tool_id"),
        ("idx_comments_user_id", "comments", "user_id"),
        ("idx_comments_parent_id", "comments", "parent_id"),
        ("idx_comments_created_at", "comments", "created_at"),
        ("idx_comments_is_deleted", "comments", "is_deleted"),

        # 分类表索引
        ("idx_categories_parent_id", "categories", "parent_id"),
        ("idx_categories_slug", "categories", "slug"),

        # UI翻译表索引
        ("idx_ui_translations_locale", "ui_translations", "locale"),
        ("idx_ui_translations_section", "ui_translations", "section"),
        ("idx_ui_translations_locale_section", "ui_translations", "(locale, section)"),

        # 爬虫日志表索引
        ("idx_crawler_logs_tool_id", "crawler_logs", "tool_id"),
        ("idx_crawler_logs_task_type", "crawler_logs", "task_type"),
        ("idx_crawler_logs_status", "crawler_logs", "status"),
        ("idx_crawler_logs_started_at", "crawler_logs", "started_at"),
    ]

    print("Adding indexes...")
    for index_name, table, columns in indexes:
        try:
            # 检查索引是否已存在
            existing = conn.execute(
                f"SELECT name FROM sqlite_master WHERE type='index' AND name='{index_name}'"
            ).fetchone()

            if existing:
                print(f"  [SKIP] Index {index_name} already exists")
                continue

            # 创建索引
            conn.execute(f"CREATE INDEX {index_name} ON {table} ({columns})")
            print(f"  [OK] Created index {index_name} on {table}({columns})")
        except sqlite3.Error as e:
            print(f"  [ERROR] Failed to create index {index_name}: {e}")


def analyze_table(conn: sqlite3.Connection):
    """分析表以更新统计信息"""
    tables = [
        "tools", "tool_translations", "users", "comments",
        "categories", "ui_translations", "crawler_logs"
    ]

    print("\nAnalyzing tables...")
    for table in tables:
        try:
            conn.execute(f"ANALYZE {table}")
            print(f"  [OK] Analyzed {table}")
        except sqlite3.Error as e:
            print(f"  [ERROR] Failed to analyze {table}: {e}")


def vacuum_database(conn: sqlite3.Connection):
    """优化数据库文件大小"""
    print("\nRunning VACUUM...")
    try:
        conn.execute("VACUUM")
        print("  [OK] Database vacuumed")
    except sqlite3.Error as e:
        print(f"  [ERROR] Failed to vacuum database: {e}")


def main():
    """主函数"""
    if not DB_PATH.exists():
        print(f"Database not found at {DB_PATH}")
        return

    print(f"Optimizing database: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)

    try:
        # 添加索引
        add_indexes(conn)

        # 分析表
        analyze_table(conn)

        # 优化数据库
        vacuum_database(conn)

        print("\n=== Database optimization complete ===")

        # 显示统计信息
        print("\nDatabase statistics:")
        stats = conn.execute(
            "SELECT name, type, sql FROM sqlite_master WHERE type='index' ORDER BY name"
        ).fetchall()

        print(f"Total indexes: {len(stats)}")

        # 显示表大小统计
        for table in ["tools", "tool_translations", "users", "comments", "categories"]:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"  {table}: {count} rows")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
