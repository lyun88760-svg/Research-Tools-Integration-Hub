"""
数据库测试数据插入脚本
插入 5 个经典的系统/算法研究工具
"""
import asyncio
import sys
from datetime import datetime
from pathlib import Path

# 添加 backend 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import select
from app.db.session import async_session_maker
from app.models.tool import Tool, ToolTranslation, Category
from app.models.user import User


# =====================================================
// 测试数据
// =====================================================
TEST_TOOLS = [
    {
        "github_repo": "Z3Prover/z3",
        "name": "Z3",
        "name_zh": "Z3 定理证明器",
        "description": "Z3 is a state-of-the art theorem prover from Microsoft Research. It is used in many applications including software verification, symbolic execution, testing, and security.",
        "description_zh": "Z3 是微软研究院开发的先进定理证明器。广泛应用于软件验证、符号执行、测试和安全领域。",
        "category_slug": "systems",
        "programming_language": "C++",
        "license": "MIT",
        "tags": ["theorem proving", "SMT solver", "formal verification", "symbolic execution"],
        "tutorial_markdown": """# Z3 安装指南

## Linux/macOS

```bash
# 使用包管理器安装
sudo apt-get install z3  # Ubuntu/Debian
brew install z3          # macOS

# 或从源码编译
git clone https://github.com/Z3Prover/z3.git
cd z3
python scripts/mk_make.py
cd build
make -j$(nproc)
sudo make install
```

## Windows

下载预编译版本: https://github.com/Z3Prover/z3/releases

## Python 使用示例

```python
from z3 import *

x = Int('x')
y = Int('y')
solve(x > 0, y > 0, x + y < 5)
```
""",
        "tutorial_markdown_zh": """# Z3 安装指南

## Linux/macOS

```bash
# 使用包管理器安装
sudo apt-get install z3  # Ubuntu/Debian
brew install z3          # macOS

# 或从源码编译
git clone https://github.com/Z3Prover/z3.git
cd z3
python scripts/mk_make.py
cd build
make -j$(nproc)
sudo make install
```

## Windows

下载预编译版本: https://github.com/Z3Prover/z3/releases

## Python 使用示例

```python
from z3 import *

x = Int('x')
y = Int('y')
solve(x > 0, y > 0, x + y < 5)
```
""",
    },
    {
        "github_repo": "valgrind/valgrind",
        "name": "Valgrind",
        "name_zh": "Valgrind 内存调试工具",
        "description": "Valgrind is an instrumentation framework for building dynamic analysis tools. It comes with a set of tools including memory error detector, thread error detector, and cache profiler.",
        "description_zh": "Valgrind 是一个用于构建动态分析工具的仪表化框架。它附带了一系列工具，包括内存错误检测器、线程错误检测器和缓存分析器。",
        "category_slug": "systems",
        "programming_language": "C",
        "license": "GPL-2.0",
        "tags": ["memory debugging", "profiling", "dynamic analysis", "debugging"],
        "tutorial_markdown": """# Valgrind 使用指南

## 安装

```bash
# Ubuntu/Debian
sudo apt-get install valgrind

# macOS
brew install valgrind

# 从源码编译
wget https://sourceware.org/pub/valgrind/valgrind-3.21.0.tar.bz2
tar -xjf valgrind-3.21.0.tar.bz2
cd valgrind-3.21.0
./configure
make -j$(nproc)
sudo make install
```

## 使用示例

```bash
# 内存错误检测
valgrind --leak-check=full ./my_program

# 性能分析
valgrind --tool=callgrind ./my_program

# 缓存分析
valgrind --tool=cachegrind ./my_program
```
""",
        "tutorial_markdown_zh": """# Valgrind 使用指南

## 安装

```bash
# Ubuntu/Debian
sudo apt-get install valgrind

# macOS
brew install valgrind

# 从源码编译
wget https://sourceware.org/pub/valgrind/valgrind-3.21.0.tar.bz2
tar -xjf valgrind-3.21.0.tar.bz2
cd valgrind-3.21.0
./configure
make -j$(nproc)
sudo make install
```

## 使用示例

```bash
# 内存错误检测
valgrind --leak-check=full ./my_program

# 性能分析
valgrind --tool=callgrind ./my_program

# 缓存分析
valgrind --tool=cachegrind ./my_program
```
""",
    },
    {
        "github_repo": "redis/redis",
        "name": "Redis",
        "name_zh": "Redis 内存数据库",
        "description": "Redis is an in-memory data structure store, used as a database, cache, and message broker. It supports strings, hashes, lists, sets, sorted sets, and more.",
        "description_zh": "Redis 是一个内存数据结构存储，用作数据库、缓存和消息代理。它支持字符串、哈希、列表、集合、有序集合等数据结构。",
        "category_slug": "distributed-systems",
        "programming_language": "C",
        "license": "BSD-3-Clause",
        "tags": ["in-memory database", "cache", "message broker", "data structures"],
        "tutorial_markdown": """# Redis 安装指南

## Linux/macOS

```bash
# 使用包管理器
sudo apt-get install redis-server  # Ubuntu
brew install redis                 # macOS

# 或从源码编译
wget https://github.com/redis/redis/archive/7.2.4.tar.gz
tar -xzf 7.2.4.tar.gz
cd redis-7.2.4
make -j$(nproc)
```

## 启动服务

```bash
# 启动 Redis 服务器
redis-server

# 使用 redis-cli 连接
redis-cli

# 基本命令
SET mykey "Hello"
GET mykey
```
""",
        "tutorial_markdown_zh": """# Redis 安装指南

## Linux/macOS

```bash
# 使用包管理器
sudo apt-get install redis-server  # Ubuntu
brew install redis                 # macOS

# 或从源码编译
wget https://github.com/redis/redis/archive/7.2.4.tar.gz
tar -xzf 7.2.4.tar.gz
cd redis-7.2.4
make -j$(nproc)
```

## 启动服务

```bash
# 启动 Redis 服务器
redis-server

# 使用 redis-cli 连接
redis-cli

# 基本命令
SET mykey "Hello"
GET mykey
```
""",
    },
    {
        "github_repo": "facebook/folly",
        "name": "Folly",
        "name_zh": "Folly Facebook 开源库",
        "description": "Folly is a library of C++ components designed to be pragmatic and useful complementing the standard library. Includes futures, strings, containers, and utilities.",
        "description_zh": "Folly 是一个 C++ 组件库，作为标准库的有用补充而设计，包含 futures、strings、containers 和实用工具。",
        "category_slug": "programming-languages",
        "programming_language": "C++",
        "license": "Apache-2.0",
        "tags": ["C++ library", "performance", "utilities", "facebook"],
        "tutorial_markdown": """# Folly 安装指南

## 依赖

```bash
# Ubuntu/Debian
sudo apt-get install \
    build-essential \
    cmake \
    libboost-all-dev \
    libdouble-conversion-dev \
    libgoogle-glog-dev \
    liblz4-dev \
    liblzma-dev \
    libsnappy-dev \
    libssl-dev \
    libzstd-dev
```

## 编译安装

```bash
git clone https://github.com/facebook/folly.git
cd folly
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install
```

## 使用示例

```cpp
#include <folly/Future.h>
#include <folly/executors/GlobalExecutor.h>

using namespace folly;

Future<int> asyncDivide(int a, int b) {
    return asyncValue([=]() {
        return a / b;
    });
}
```
""",
        "tutorial_markdown_zh": """# Folly 安装指南

## 依赖

```bash
# Ubuntu/Debian
sudo apt-get install \
    build-essential \
    cmake \
    libboost-all-dev \
    libdouble-conversion-dev \
    libgoogle-glog-dev \
    liblz4-dev \
    liblzma-dev \
    libsnappy-dev \
    libssl-dev \
    libzstd-dev
```

## 编译安装

```bash
git clone https://github.com/facebook/folly.git
cd folly
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install
```

## 使用示例

```cpp
#include <folly/Future.h>
#include <folly/executors/GlobalExecutor.h>

using namespace folly;

Future<int> asyncDivide(int a, int b) {
    return asyncValue([=]() {
        return a / b;
    });
}
```
""",
    },
    {
        "github_repo": "google/sanitizers",
        "name": "Google Sanitizers",
        "name_zh": "Google 动态分析工具集",
        "description": "AddressSanitizer, MemorySanitizer, ThreadSanitizer, UBSan, and more dynamic analysis tools from Google. Integrated into LLVM/Clang and GCC.",
        "description_zh": "来自 Google 的动态分析工具集，包括 AddressSanitizer、MemorySanitizer、ThreadSanitizer、UBSan 等。已集成到 LLVM/Clang 和 GCC 中。",
        "category_slug": "systems",
        "programming_language": "C/C++",
        "license": "Apache-2.0",
        "tags": ["sanitizer", "memory safety", "thread safety", "debugging", "LLVM"],
        "tutorial_markdown": """# Google Sanitizers 使用指南

## 编译支持

大多数现代编译器已内置 Sanitizers：

```bash
# 检查编译器支持
clang --version  # 推荐使用 Clang 14+

# AddressSanitizer 示例
clang -fsanitize=address -g -O1 program.c -o program

# MemorySanitizer 示例
clang -fsanitize=memory -g -O1 program.c -o program

# ThreadSanitizer 示例
clang -fsanitize=thread -g -O1 program.c -o program
```

## 常用 Sanitizers

| 工具 | 用途 | 编译选项 |
|------|------|----------|
| ASan | 内存错误检测 | `-fsanitize=address` |
| MSan | 未初始化内存 | `-fsanitize=memory` |
| TSan | 数据竞争检测 | `-fsanitize=thread` |
| UBSan | 未定义行为 | `-fsanitize=undefined` |

## 运行

```bash
# 设置额外选项
ASAN_OPTIONS=detect_leaks=1 ./program

# 保存符号信息
export ASAN_SYMBOLIZER_PATH=/usr/bin/llvm-symbolizer
```
""",
        "tutorial_markdown_zh": """# Google Sanitizers 使用指南

## 编译支持

大多数现代编译器已内置 Sanitizers：

```bash
# 检查编译器支持
clang --version  # 推荐使用 Clang 14+

# AddressSanitizer 示例
clang -fsanitize=address -g -O1 program.c -o program

# MemorySanitizer 示例
clang -fsanitize=memory -g -O1 program.c -o program

# ThreadSanitizer 示例
clang -fsanitize=thread -g -O1 program.c -o program
```

## 常用 Sanitizers

| 工具 | 用途 | 编译选项 |
|------|------|----------|
| ASan | 内存错误检测 | `-fsanitize=address` |
| MSan | 未初始化内存 | `-fsanitize=memory` |
| TSan | 数据竞争检测 | `-fsanitize=thread` |
| UBSan | 未定义行为 | `-fsanitize=undefined` |

## 运行

```bash
# 设置额外选项
ASAN_OPTIONS=detect_leaks=1 ./program

# 保存符号信息
export ASAN_SYMBOLIZER_PATH=/usr/bin/llvm-symbolizer
```
""",
    },
]


async def insert_test_data():
    """插入测试数据"""
    print("开始插入测试数据...")

    async with async_session_maker() as db:
        # 1. 获取或创建分类
        print("\n[1/4] 创建分类...")

        # 检查是否已有分类
        stmt = select(Category).where(Category.slug == "systems")
        result = await db.execute(stmt)
        systems_cat = result.scalar_one_or_none()

        if not systems_cat:
            systems_cat = Category(
                name_en="Systems",
                name_zh="系统",
                slug="systems",
                icon="server"
            )
            db.add(systems_cat)
            await db.flush()
            print(f"  - 创建分类: systems")

        # 检查分布式系统分类
        stmt = select(Category).where(Category.slug == "distributed-systems")
        result = await db.execute(stmt)
        dist_cat = result.scalar_one_or_none()

        if not dist_cat:
            dist_cat = Category(
                name_en="Distributed Systems",
                name_zh="分布式系统",
                slug="distributed-systems",
                icon="network",
                parent_id=systems_cat.id
            )
            db.add(dist_cat)
            await db.flush()
            print(f"  - 创建分类: distributed-systems")

        # 检查编程语言分类
        stmt = select(Category).where(Category.slug == "programming-languages")
        result = await db.execute(stmt)
        prog_cat = result.scalar_one_or_none()

        if not prog_cat:
            prog_cat = Category(
                name_en="Programming Languages",
                name_zh="编程语言",
                slug="programming-languages",
                icon="code"
            )
            db.add(prog_cat)
            await db.flush()
            print(f"  - 创建分类: programming-languages")

        # 2. 获取或创建管理员用户
        print("\n[2/4] 创建管理员用户...")

        stmt = select(User).where(User.email == "admin@research-tools.dev")
        result = await db.execute(stmt)
        admin_user = result.scalar_one_or_none()

        if not admin_user:
            from app.core.security import get_password_hash
            admin_user = User(
                email="admin@research-tools.dev",
                username="admin",
                password_hash=get_password_hash("admin123"),
                role="admin"
            )
            db.add(admin_user)
            await db.flush()
            print(f"  - 创建管理员: admin@research-tools.dev (密码: admin123)")

        # 3. 插入工具数据
        print("\n[3/4] 插入工具数据...")

        for tool_data in TEST_TOOLS:
            # 检查工具是否已存在
            stmt = select(Tool).where(Tool.github_repo == tool_data["github_repo"])
            result = await db.execute(stmt)
            existing_tool = result.scalar_one_or_none()

            if existing_tool:
                print(f"  - 跳过 (已存在): {tool_data['github_repo']}")
                continue

            # 确定分类
            category_map = {
                "systems": systems_cat.id,
                "distributed-systems": dist_cat.id,
                "programming-languages": prog_cat.id,
            }
            category_id = category_map.get(tool_data["category_slug"], systems_cat.id)

            # 创建工具
            tool = Tool(
                category_id=category_id,
                github_repo=tool_data["github_repo"],
                programming_language=tool_data["programming_language"],
                license=tool_data["license"],
                status="approved",
                is_verified=True,
                is_featured=True,
                github_stars=0,  # 实际会被爬虫更新
                created_by=admin_user.id,
                approved_by=admin_user.id
            )
            db.add(tool)
            await db.flush()

            # 创建英文翻译
            en_translation = ToolTranslation(
                tool_id=tool.id,
                locale="en",
                name=tool_data["name"],
                description=tool_data["description"],
                tags=tool_data["tags"],
                tutorial_markdown=tool_data["tutorial_markdown"]
            )
            db.add(en_translation)

            # 创建中文翻译
            zh_translation = ToolTranslation(
                tool_id=tool.id,
                locale="zh",
                name=tool_data["name_zh"],
                description=tool_data["description_zh"],
                tags=tool_data["tags"],
                tutorial_markdown=tool_data["tutorial_markdown_zh"]
            )
            db.add(zh_translation)

            print(f"  - 已添加: {tool_data['name']} ({tool_data['github_repo']})")

        # 提交所有更改
        await db.commit()

    print("\n[4/4] 完成!")
    print("\n测试数据插入成功!")
    print("\n管理员账号:")
    print("  邮箱: admin@research-tools.dev")
    print("  密码: admin123")


async def main():
    """主函数"""
    try:
        await insert_test_data()
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
