"""
数据库初始化脚本
创建数据库表并插入示例数据
"""
import asyncio
import sqlite3
import json
from pathlib import Path
from datetime import datetime

# 数据库路径
DB_PATH = Path(__file__).parent / "data" / "research_tools.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def init_tables(conn: sqlite3.Connection):
    """初始化数据库表"""

    # 用户表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email VARCHAR(255) UNIQUE NOT NULL,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) DEFAULT 'user',
            avatar_url VARCHAR(500),
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 分类表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER REFERENCES categories(id),
            name_en VARCHAR(255) NOT NULL,
            name_zh VARCHAR(255) NOT NULL,
            slug VARCHAR(100) UNIQUE NOT NULL,
            icon VARCHAR(100),
            sort_order INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 工具表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER REFERENCES categories(id),
            github_repo VARCHAR(255) UNIQUE,
            official_url VARCHAR(500),
            download_url VARCHAR(500),
            logo_url VARCHAR(500),
            license VARCHAR(100),
            programming_language VARCHAR(50),
            current_version VARCHAR(50),
            github_stars INTEGER DEFAULT 0,
            github_forks INTEGER DEFAULT 0,
            github_watchers INTEGER DEFAULT 0,
            last_commit_date TIMESTAMP,
            download_count INTEGER DEFAULT 0,
            view_count INTEGER DEFAULT 0,
            rating_sum INTEGER DEFAULT 0,
            rating_count INTEGER DEFAULT 0,
            is_featured BOOLEAN DEFAULT 0,
            is_verified BOOLEAN DEFAULT 0,
            status VARCHAR(20) DEFAULT 'pending',
            created_by INTEGER REFERENCES users(id),
            approved_by INTEGER REFERENCES users(id),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            csdn_install_url VARCHAR(500),
            csdn_usage_url VARCHAR(500),
            csdn_install_title VARCHAR(255),
            csdn_usage_title VARCHAR(255)
        )
    """)

    # 添加新列（如果不存在）
    try:
        conn.execute("ALTER TABLE tools ADD COLUMN csdn_install_url VARCHAR(500)")
    except:
        pass
    try:
        conn.execute("ALTER TABLE tools ADD COLUMN csdn_usage_url VARCHAR(500)")
    except:
        pass
    try:
        conn.execute("ALTER TABLE tools ADD COLUMN csdn_install_title VARCHAR(255)")
    except:
        pass
    try:
        conn.execute("ALTER TABLE tools ADD COLUMN csdn_usage_title VARCHAR(255)")
    except:
        pass

    # 工具官网映射表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tool_url_mappings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            github_repo VARCHAR(255) UNIQUE NOT NULL,
            official_url VARCHAR(500) NOT NULL,
            source VARCHAR(50) DEFAULT 'manual',
            is_active BOOLEAN DEFAULT 1,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 工具翻译表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tool_translations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_id INTEGER NOT NULL REFERENCES tools(id) ON DELETE CASCADE,
            locale VARCHAR(10) NOT NULL,
            name VARCHAR(255) NOT NULL,
            description TEXT,
            tutorial_markdown TEXT,
            installation_guide TEXT,
            tags VARCHAR(500),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(tool_id, locale)
        )
    """)

    # 工具提交表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tool_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_by INTEGER NOT NULL REFERENCES users(id),
            github_repo VARCHAR(255),
            name VARCHAR(255) NOT NULL,
            description TEXT,
            official_url VARCHAR(500),
            logo_url VARCHAR(500),
            download_url VARCHAR(500),
            programming_language VARCHAR(100),
            license VARCHAR(100),
            tags VARCHAR(500),
            category_id INTEGER REFERENCES categories(id),
            status VARCHAR(20) DEFAULT 'pending',
            reviewed_by INTEGER REFERENCES users(id),
            reviewed_at TIMESTAMP,
            review_comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 用户收藏表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            tool_id INTEGER NOT NULL REFERENCES tools(id) ON DELETE CASCADE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, tool_id)
        )
    """)

    # 用户浏览历史表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS browse_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            tool_id INTEGER NOT NULL REFERENCES tools(id) ON DELETE CASCADE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, tool_id)
        )
    """)

    # 向量表 (sqlite-vec)
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS tool_embeddings_vec
            USING vec0(
                tool_id INTEGER PRIMARY KEY,
                embedding float[1536]
            )
        """)
    except Exception as e:
        print(f"Note: sqlite-vec not available: {e}")
        # 创建备用表
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tool_embeddings_vec (
                tool_id INTEGER PRIMARY KEY,
                embedding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    conn.commit()
    print("[OK] Database tables created")


def insert_sample_data(conn: sqlite3.Connection):
    """插入示例数据"""

    # 插入管理员用户 (密码: admin123)
    # 使用 passlib 生成哈希 (这里使用简单哈希作为示例)
    admin_password_hash = "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.G/pVHvPLZZwK7O"  # admin123

    try:
        conn.execute("""
            INSERT INTO users (email, username, password_hash, role)
            VALUES ('admin@example.com', 'admin', ?, 'admin')
        """, (admin_password_hash,))
    except sqlite3.IntegrityError:
        pass  # 用户已存在

    # 插入分类
    categories = [
        ("systems", "Systems", "系统", None, 1),
        ("algorithms", "Algorithms", "算法", None, 2),
        ("distributed", "Distributed Systems", "分布式系统", None, 3),
        ("security", "Security", "安全", None, 4),
        ("network", "Networking", "网络", None, 5),
        ("databases", "Databases", "数据库", None, 6),
        ("languages", "Programming Languages", "编程语言", None, 7),
        ("ai", "Artificial Intelligence", "人工智能", None, 8),
        ("tools", "Developer Tools", "开发工具", None, 9),
    ]

    for slug, name_en, name_zh, parent_id, order in categories:
        try:
            conn.execute("""
                INSERT INTO categories (slug, name_en, name_zh, parent_id, sort_order)
                VALUES (?, ?, ?, ?, ?)
            """, (slug, name_en, name_zh, parent_id, order))
        except sqlite3.IntegrityError:
            pass

    # 插入经典系统/算法工具
    tools = [
        # 操作系统/系统
        ("Linux", "A free and open-source operating system kernel, the foundation of many distributions.", "免费开源操作系统内核，是众多发行版的基础。", "torvalds/linux", "systems"),
        ("Docker", "A platform for developing, shipping, and running applications in containers.", "用于在容器中开发、部署和运行应用的平台。", "docker/cli", "systems"),
        ("Kubernetes", "An open-source container orchestration platform for automating deployment and scaling.", "开源容器编排平台，用于自动化部署和扩展。", "kubernetes/kubernetes", "systems"),

        # 算法/理论
        ("Z3", "An efficient theorem prover from Microsoft Research.", "微软研究院开发的高效定理证明器。", "microsoft/z3", "algorithms"),
        ("LLVM", "A collection of modular and reusable compiler and toolchain technologies.", "模块化可复用编译器和工具链技术集合。", "llvm/llvm-project", "algorithms"),
        ("CUDA", "A parallel computing platform and API for GPU computing.", "GPU计算的并行计算平台和API。", "NVIDIA/cuda-samples", "algorithms"),

        # 分布式系统
        ("etcd", "A distributed, reliable key-value store for critical data.", "用于关键数据的分布式可靠键值存储。", "etcd-io/etcd", "distributed"),
        ("Redis", "In-memory data structure store, used as database, cache, and message broker.", "内存数据结构存储，用作数据库、缓存和消息代理。", "redis/redis", "distributed"),
        ("gRPC", "A high-performance, open-source RPC framework.", "高性能开源RPC框架。", "grpc/grpc", "distributed"),
        ("Consul", "A service networking solution for service discovery and configuration.", "服务网络解决方案，用于服务发现和配置。", "hashicorp/consul", "distributed"),

        # 数据库
        ("PostgreSQL", "The world's most advanced open-source relational database.", "世界上最先进的开源关系型数据库。", "postgres/postgres", "databases"),
        ("MySQL", "The world's most popular open-source database.", "世界上最流行的开源数据库。", "mysql/mysql-server", "databases"),
        ("SQLite", "A C-language library implementing a small, fast, SQL database engine.", "C语言库实现的轻量级SQL数据库引擎。", "sqlite/sqlite", "databases"),
        ("ClickHouse", "Open-source column-oriented DBMS for real-time analytical reporting.", "开源列式数据库，实时生成分析报告。", "ClickHouse/ClickHouse", "databases"),
        ("MongoDB", "A source-available cross-platform document-oriented database.", "跨平台面向文档的数据库。", "mongodb/mongo", "databases"),

        # 编程语言
        ("Rust", "A language empowering everyone to build reliable and efficient software.", "一门让每个人都能构建可靠高效软件的编程语言。", "rust-lang/rust", "languages"),
        ("Go", "An open-source programming language supported by Google.", "谷歌支持的开源编程语言。", "golang/go", "languages"),
        ("Python", "A programming language that lets you work quickly.", "快速上手的编程语言。", "python/cpython", "languages"),

        # AI/机器学习
        ("TensorFlow", "An end-to-end open source platform for machine learning.", "端到端开源机器学习平台。", "tensorflow/tensorflow", "ai"),
        ("PyTorch", "An open source machine learning framework.", "开源机器学习框架。", "pytorch/pytorch", "ai"),
        ("LangChain", "A framework for developing applications powered by LLMs.", "用于开发大语言模型应用的框架。", "langchain-ai/langchain", "ai"),

        # 开发工具
        ("Git", "A distributed version control system for tracking changes.", "分布式版本控制系统，用于追踪代码变更。", "git-for-windows/git", "tools"),
        ("VS Code", "Code editing. Redefined.", "重新定义的代码编辑器。", "microsoft/vscode", "tools"),
        ("Neovim", "Hyperextensible Vim-based text editor", "基于Vim的可扩展文本编辑器。", "neovim/neovim", "tools"),

        # 网络
        ("Nginx", "An HTTP and reverse proxy server.", "HTTP和反向代理服务器。", "nginx/nginx", "network"),
        ("Caddy", "A powerful, enterprise-ready, reverse proxy with automatic TLS.", "强大的企业级反向代理，自动TLS。", "caddyserver/caddy", "network"),

        # 安全
        ("OpenSSL", "Cryptography and SSL/TLS toolkit.", "加密和SSL/TLS工具包。", "openssl/openssl", "security"),
        ("WireGuard", "Fast, modern, secure VPN tunnel.", "快速、现代、安全的VPN隧道。", "WireGuard/WireGuard", "security"),
    ]

    conn.commit()

    for name_en, desc_en, desc_zh, github_repo, category_slug in tools:
        # 获取分类 ID
        cursor = conn.execute("SELECT id FROM categories WHERE slug = ?", (category_slug,))
        category_id = cursor.fetchone()[0]

        # 插入工具
        try:
            cursor = conn.execute("""
                INSERT INTO tools (category_id, github_repo, current_version, github_stars, status)
                VALUES (?, ?, 'latest', 0, 'approved')
            """, (category_id, github_repo))
            tool_id = cursor.lastrowid

            # 插入英文翻译
            conn.execute("""
                INSERT INTO tool_translations (tool_id, locale, name, description, tags)
                VALUES (?, 'en', ?, ?, ?)
            """, (tool_id, name_en, desc_en, json.dumps([category_slug, "research", "tool"])))

            # 插入中文翻译
            conn.execute("""
                INSERT INTO tool_translations (tool_id, locale, name, description, tags)
                VALUES (?, 'zh', ?, ?, ?)
            """, (tool_id, name_en, desc_zh, json.dumps([category_slug, "研究", "工具"])))

        except sqlite3.IntegrityError:
            pass  # 工具已存在

    conn.commit()
    print("[OK] Sample data inserted")


def main():
    """主函数"""
    print(f"Initializing database at: {DB_PATH}")

    conn = sqlite3.connect(str(DB_PATH))

    # 启用外键
    conn.execute("PRAGMA foreign_keys = ON")

    init_tables(conn)
    insert_sample_data(conn)

    # 验证数据
    cursor = conn.execute("SELECT COUNT(*) FROM tools")
    tool_count = cursor.fetchone()[0]

    cursor = conn.execute("SELECT COUNT(*) FROM categories")
    category_count = cursor.fetchone()[0]

    print(f"\n[OK] Database initialized successfully!")
    print(f"  - Categories: {category_count}")
    print(f"  - Tools: {tool_count}")

    conn.close()


if __name__ == "__main__":
    main()
