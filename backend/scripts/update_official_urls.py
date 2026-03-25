"""
更新所有工具的官网链接
"""
import sqlite3

# 常见工具的官网映射
OFFICIAL_URLS = {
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
}


def main():
    db_path = "data/research_tools.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 获取所有工具
    cursor.execute("SELECT id, github_repo FROM tools")
    tools = cursor.fetchall()

    updated = 0
    for tool_id, github_repo in tools:
        if github_repo in OFFICIAL_URLS:
            url = OFFICIAL_URLS[github_repo]
            cursor.execute(
                "UPDATE tools SET official_url = ? WHERE id = ?",
                (url, tool_id)
            )
            updated += 1
            print(f"Updated {github_repo} -> {url}")

    conn.commit()
    print(f"\nTotal updated: {updated}/{len(tools)}")

    # 显示更新后的结果
    cursor.execute("SELECT id, github_repo, official_url FROM tools WHERE official_url IS NOT NULL")
    updated_tools = cursor.fetchall()
    print(f"\nTools with official_url: {len(updated_tools)}")
    for tool_id, repo, url in updated_tools[:10]:
        print(f"  {tool_id}: {repo} -> {url}")

    conn.close()


if __name__ == "__main__":
    main()
