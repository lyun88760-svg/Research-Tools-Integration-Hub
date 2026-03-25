"""
初始化工具官网映射数据
从现有工具中提取已有的 official_url，并添加常用工具的默认映射
"""
import sqlite3
from datetime import datetime

# 常用工具的官网映射（作为默认值）
DEFAULT_URL_MAPPINGS = {
    # 基础工具
    "Z3Prover/z3": "https://microsoft.github.io/z3",
    "microsoft/z3": "https://microsoft.github.io/z3",
    "redis/redis": "https://redis.io",
    "sqlite/sqlite": "https://www.sqlite.org",
    "ClickHouse/ClickHouse": "https://clickhouse.com",
    "microsoft/typescript": "https://www.typescriptlang.org",
    "tensorflow/tensorflow": "https://www.tensorflow.org",
    "pytorch/pytorch": "https://pytorch.org",
    "microsoft/vscode": "https://code.visualstudio.com",
    "nodejs/node": "https://nodejs.org",
    "golang/go": "https://go.dev",
    "rust-lang/rust": "https://www.rust-lang.org",
    "python/cpython": "https://www.python.org",
    "facebook/react": "https://react.dev",
    "vuejs/vue": "https://vuejs.org",
    "angular/angular": "https://angular.io",
    "kubernetes/kubernetes": "https://kubernetes.io",
    "docker/cli": "https://www.docker.com",
    "nginx/nginx": "https://nginx.org",
    "apache/kafka": "https://kafka.apache.org",
    "elasticsearch/elasticsearch": "https://www.elastic.co",
    "postgresql/postgresql": "https://www.postgresql.org",
    "mysql/mysql-server": "https://www.mysql.com",
    "mongodb/mongo": "https://www.mongodb.com",
    "apache/spark": "https://spark.apache.org",
    "apache/hadoop": "https://hadoop.apache.org",
    "grpc/grpc": "https://grpc.io",
    "protocolbuffers/protobuf": "https://protobuf.dev",
    "tensorflow/tensorboard": "https://tensorboard.dev",
    "matplotlib/matplotlib": "https://matplotlib.org",
    "numpy/numpy": "https://numpy.org",
    "pandas-dev/pandas": "https://pandas.pydata.org",
    # 额外工具
    "torvalds/linux": "https://www.kernel.org",
    "llvm/llvm-project": "https://llvm.org",
    "etcd-io/etcd": "https://etcd.io",
    "hashicorp/consul": "https://www.consul.io",
    "postgres/postgres": "https://www.postgresql.org",
    "langchain-ai/langchain": "https://python.langchain.com",
    "git-for-windows/git": "https://git-scm.com",
    "neovim/neovim": "https://neovim.io",
    "caddyserver/caddy": "https://caddyserver.com",
    "openssl/openssl": "https://www.openssl.org",
    "WireGuard/WireGuard": "https://www.wireguard.com",
    "NVIDIA/cuda-samples": "https://developer.nvidia.com/cuda",
    # 更多常用工具
    "apache/arrow": "https://arrow.apache.org",
    "numpy/numpy": "https://numpy.org",
    "scipy/scipy": "https://scipy.org",
    "scikit-learn/scikit-learn": "https://scikit-learn.org",
    "keras-team/keras": "https://keras.io",
    "jupyter/notebook": "https://jupyter.org",
    "jupyterlab/jupyterlab": "https://jupyterlab.readthedocs.io",
    "ipython/ipython": "https://ipython.org",
    "pandas-dev/pandas": "https://pandas.pydata.org",
    "matplotlib/matplotlib": "https://matplotlib.org",
    "plotly/plotly.py": "https://plotly.com/python",
    "streamlit/streamlit": "https://streamlit.io",
    "gradio/gradio": "https://gradio.app",
    "fastapi/fastapi": "https://fastapi.tiangolo.com",
    "django/django": "https://www.djangoproject.com",
    "flask-dev/flask": "https://flask.palletsprojects.com",
    "pallets/click": "https://click.palletsprojects.com",
    "sqlalchemy/sqlalchemy": "https://www.sqlalchemy.org",
    "psycopg/psycopg2": "https://www.psycopg.org",
    "redis/redis-py": "https://redis.io/docs/latest/api/python/",
    "elastic/elasticsearch-py": "https://elasticsearch-py.readthedocs.io",
    "pytest-dev/pytest": "https://docs.pytest.org",
    "tox-dev/tox": "https://tox.wiki",
    "pre-commit/pre-commit": "https://pre-commit.com",
    "git/git": "https://git-scm.com",
    "github/git-lfs": "https://git-lfs.github.com",
    "tqdm/tqdm": "https://tqdm.github.io",
    "psf/black": "https://black.readthedocs.io",
    "pycqa/flake8": "https://flake8.pycqa.org",
    "pyflakes/pyflakes": "https://github.com/PyCQA/pyflakes",
    " pylint-dev/pylint": "https://pylint.readthedocs.io",
    "mypy/mypy": "https://mypy.readthedocs.io",
    "python/mypy": "https://mypy.readthedocs.io",
    "pyarmor/pyarmor": "https://pyarmor.readthedocs.io",
}


def main():
    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 确保表存在
    cursor.execute("""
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

    # 1. 从现有工具表中提取已有的 official_url
    cursor.execute("""
        SELECT github_repo, official_url FROM tools
        WHERE official_url IS NOT NULL AND official_url != ''
    """)
    existing_urls = cursor.fetchall()

    imported = 0
    for github_repo, official_url in existing_urls:
        # 检查是否已存在
        cursor.execute("SELECT id FROM tool_url_mappings WHERE github_repo = ?", (github_repo,))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO tool_url_mappings (github_repo, official_url, source)
                VALUES (?, ?, ?)
            """, (github_repo, official_url, "imported"))
            imported += 1
            print(f"Imported: {github_repo} -> {official_url}")

    print(f"\n从工具表导入了 {imported} 条记录")

    # 2. 添加默认映射（针对还没有映射的工具）
    cursor.execute("SELECT github_repo FROM tool_url_mappings")
    existing_repos = {row[0] for row in cursor.fetchall()}

    added = 0
    for github_repo, official_url in DEFAULT_URL_MAPPINGS.items():
        if github_repo not in existing_repos:
            cursor.execute("""
                INSERT INTO tool_url_mappings (github_repo, official_url, source)
                VALUES (?, ?, ?)
            """, (github_repo, official_url, "default"))
            added += 1
            print(f"Added default: {github_repo} -> {official_url}")

    print(f"\n添加了 {added} 条默认映射")

    conn.commit()

    # 显示统计
    cursor.execute("SELECT COUNT(*) FROM tool_url_mappings")
    total = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM tool_url_mappings WHERE is_active = 1")
    active = cursor.fetchone()[0]

    print(f"\n总计: {total} 条映射, {active} 条激活")

    # 显示所有映射
    cursor.execute("SELECT github_repo, official_url, source FROM tool_url_mappings ORDER BY github_repo")
    print("\n所有映射:")
    for repo, url, source in cursor.fetchall():
        print(f"  {repo} -> {url} ({source})")

    conn.close()


if __name__ == "__main__":
    main()
