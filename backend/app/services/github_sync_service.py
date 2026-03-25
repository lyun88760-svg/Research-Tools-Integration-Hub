"""
GitHub 自动化同步服务
使用 APScheduler 定时更新工具的 GitHub 信息
"""
import httpx
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.models.tool import Tool, ToolTranslation, ToolUrlMapping
from app.db.session import async_session_maker
from app.services.website_crawler_service import crawl_website


# =====================================================
# GitHub API 客户端
# =====================================================
class GitHubAPIClient:
    """GitHub API 客户端"""

    BASE_URL = "https://api.github.com"
    RATE_LIMIT_THRESHOLD = 10  # 剩余请求低于此值时暂停

    def __init__(self, token: Optional[str] = None):
        self.token = token or settings.GITHUB_TOKEN
        self.headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"

    async def get_repo_info(self, owner: str, repo: str) -> Dict[str, Any]:
        """
        获取仓库基本信息

        Returns:
            {
                "stargazers_count": int,
                "forks_count": int,
                "watchers_count": int,
                "default_branch": str,
                "homepage": str (官网链接)
            }
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            data = response.json()

            return {
                "stargazers_count": data.get("stargazers_count", 0),
                "forks_count": data.get("forks_count", 0),
                "watchers_count": data.get("watchers_count", 0),
                "default_branch": data.get("default_branch", "main"),
                "pushed_at": data.get("pushed_at"),
                "homepage": data.get("homepage")  # 官网链接
            }

    async def get_latest_release(self, owner: str, repo: str) -> Optional[Dict[str, Any]]:
        """
        获取最新 Release

        Returns:
            {
                "tag_name": str,
                "zipball_url": str,
                "tarball_url": str,
                "published_at": str,
                "assets": [{"browser_download_url": str, "name": str}]
            } or None
        """
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/releases/latest"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)

            if response.status_code == 404:
                return None

            response.raise_for_status()
            data = response.json()

            return {
                "tag_name": data.get("tag_name"),
                "zipball_url": data.get("zipball_url"),
                "tarball_url": data.get("tarball_url"),
                "published_at": data.get("published_at"),
                "assets": data.get("assets", [])
            }

    async def get_latest_tag(self, owner: str, repo: str) -> Optional[str]:
        """获取最新 Tag"""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/tags?per_page=1"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            data = response.json()

            if data:
                return data[0].get("name")
            return None

    def get_download_url(self, release: Dict[str, Any]) -> Optional[str]:
        """
        从 release 中提取下载链接

        优先获取预编译二进制文件
        """
        assets = release.get("assets", [])

        # 查找常见的预编译包
        priority_names = [
            "x86_64", "amd64", "aarch64", "arm64",
            "darwin", "linux", "windows",
            ".tar.gz", ".zip", ".deb", ".rpm"
        ]

        for asset in assets:
            name = asset.get("name", "").lower()
            for priority in priority_names:
                if priority in name:
                    return asset.get("browser_download_url")

        # 返回第一个资产
        if assets:
            return assets[0].get("browser_download_url")

        # 回退到源码包
        return release.get("zipball_url")


# =====================================================
# 同步服务
# =====================================================
class GitHubSyncService:
    """GitHub 同步服务"""

    # 常见组织的官网映射
    ORG_URL_MAP = {
        "microsoft": "https://learn.microsoft.com",
        "google": "https://developer.android.com",
        "facebook": "https://developers.facebook.com",
        "amazon": "https://aws.amazon.com",
        "netflix": "https://netflix.github.io",
        "uber": "https://uber.github.io",
        "twitter": "https://twitter.github.io",
        "airbnb": "https://airbnb.github.io",
        "shopify": "shopify.github.io",
    }

    # 常见工具的官网映射
    TOOL_URL_MAP = {
        "typescript": "https://www.typescriptlang.org",
        "react": "https://react.dev",
        "vue": "https://vuejs.org",
        "angular": "https://angular.io",
        "node": "https://nodejs.org",
        "python": "https://www.python.org",
        "rust": "https://www.rust-lang.org",
        "go": "https://go.dev",
        "redis": "https://redis.io",
        "docker": "https://www.docker.com",
        "kubernetes": "https://kubernetes.io",
        "tensorflow": "https://www.tensorflow.org",
        "pytorch": "https://pytorch.org",
        "sqlite": "https://www.sqlite.org",
        "postgresql": "https://www.postgresql.org",
        "mysql": "https://www.mysql.com",
        "mongodb": "https://www.mongodb.com",
        "elasticsearch": "https://www.elastic.co",
        "kafka": "https://kafka.apache.org",
        "rabbitmq": "https://www.rabbitmq.com",
        "nginx": "https://nginx.org",
        "apache": "https://httpd.apache.org",
        "z3": "https://microsoft.github.io/z3",
        "linux": "https://www.kernel.org",
        "llvm-project": "https://llvm.org",
        "etcd": "https://etcd.io",
        "consul": "https://www.consul.io",
        "langchain": "https://python.langchain.com",
        "git": "https://git-scm.com",
        "neovim": "https://neovim.io",
        "caddy": "https://caddyserver.com",
        "openssl": "https://www.openssl.org",
        "wireguard": "https://www.wireguard.com",
        "cuda-samples": "https://developer.nvidia.com/cuda",
    }

    def __init__(self):
        self.github_client = GitHubAPIClient()
        self.sync_results: Dict[str, Any] = {}
        self._url_mapping_cache: Dict[str, str] = {}

    async def load_url_mappings_to_cache(self):
        """启动时加载所有URL映射到缓存"""
        async with async_session_maker() as db:
            stmt = select(ToolUrlMapping).where(ToolUrlMapping.is_active == True)
            result = await db.execute(stmt)
            mappings = result.scalars().all()

            for mapping in mappings:
                # 存储原始和 lowercase 版本以处理大小写
                self._url_mapping_cache[mapping.github_repo] = mapping.official_url
                self._url_mapping_cache[mapping.github_repo.lower()] = mapping.official_url

            print(f"Loaded {len(self._url_mapping_cache)} URL mappings to cache")

    async def get_official_url_from_db(self, github_repo: str) -> Optional[str]:
        """
        从数据库获取官网 URL 映射
        """
        if not github_repo:
            return None

        # 先检查缓存 (尝试原始和 lowercase)
        repo_key = github_repo
        if repo_key not in self._url_mapping_cache:
            repo_key = github_repo.lower()

        if repo_key in self._url_mapping_cache:
            return self._url_mapping_cache[repo_key]

        # 缓存未命中，从数据库查询
        async with async_session_maker() as db:
            stmt = select(ToolUrlMapping).where(
                ToolUrlMapping.github_repo == github_repo,
                ToolUrlMapping.is_active == True
            )
            result = await db.execute(stmt)
            mapping = result.scalar_one_or_none()

            # 如果没找到，尝试 lowercase 查询
            if not mapping:
                stmt = select(ToolUrlMapping).where(
                    ToolUrlMapping.github_repo == github_repo.lower(),
                    ToolUrlMapping.is_active == True
                )
                result = await db.execute(stmt)
                mapping = result.scalar_one_or_none()

            if mapping:
                # 更新缓存
                self._url_mapping_cache[mapping.github_repo] = mapping.official_url
                self._url_mapping_cache[mapping.github_repo.lower()] = mapping.official_url
                return mapping.official_url

        return None

    def _infer_official_url(self, owner: str, repo: str) -> Optional[str]:
        """
        从 GitHub repo 推断官网 URL
        """
        repo_lower = repo.lower()
        owner_lower = owner.lower()

        # 先检查工具名映射
        if repo_lower in self.TOOL_URL_MAP:
            return self.TOOL_URL_MAP[repo_lower]

        # 检查组织映射
        if owner_lower in self.ORG_URL_MAP:
            org_url = self.ORG_URL_MAP[owner_lower]
            return f"{org_url}/{repo}"

        # 尝试常见的官网模式
        common_patterns = [
            f"https://{repo}.js.org",
            f"https://{repo}.org",
            f"https://{repo.lower()}.com",
            f"https://www.{repo.lower()}.io",
            f"https://{owner.lower()}.github.io/{repo}",
            f"https://{owner.lower()}-{repo.lower()}.github.io",
        ]

        # 返回第一个作为推断（实际使用需要验证）
        # 这里返回 None 让前端不显示无效链接
        return None

    async def sync_single_tool(self, tool: Tool) -> Dict[str, Any]:
        """
        同步单个工具

        Returns:
            {
                "tool_id": int,
                "github_repo": str,
                "updated": bool,
                "stars": int,
                "forks": int,
                "version": str,
                "download_url": str,
                "error": str or None
            }
        """
        if not tool.github_repo:
            return {"tool_id": tool.id, "error": "No GitHub repo"}

        try:
            # 解析 owner/repo
            parts = tool.github_repo.split("/")
            if len(parts) != 2:
                return {"tool_id": tool.id, "error": "Invalid repo format"}

            owner, repo = parts

            # 1. 获取仓库统计信息
            repo_info = await self.github_client.get_repo_info(owner, repo)

            # 2. 获取最新版本
            release = await self.github_client.get_latest_release(owner, repo)
            version = None
            download_url = None

            if release:
                version = release.get("tag_name")
                download_url = self.github_client.get_download_url(release)
            else:
                # 没有 Release，尝试获取 Tag
                version = await self.github_client.get_latest_tag(owner, repo)

            # 3. 构建更新数据
            update_data = {
                "github_stars": repo_info.get("stargazers_count", 0),
                "github_forks": repo_info.get("forks_count", 0),
                "github_watchers": repo_info.get("watchers_count", 0),
            }

            # 更新官网链接（优先级：数据库映射 > GitHub homepage > 推断）
            homepage = None

            # 1) 首先从数据库映射表获取
            homepage = await self.get_official_url_from_db(tool.github_repo)

            # 2) 如果数据库没有，尝试 GitHub API homepage
            if not homepage:
                homepage = repo_info.get("homepage")

            # 3) 如果 GitHub 没有，使用推断
            if not homepage:
                homepage = self._infer_official_url(owner, repo)

            if homepage:
                update_data["official_url"] = homepage

            if version and version != tool.current_version:
                update_data["current_version"] = version

            if download_url:
                update_data["download_url"] = download_url

            # 4. 更新数据库
            async with async_session_maker() as db:
                stmt = select(Tool).where(Tool.id == tool.id)
                result = await db.execute(stmt)
                db_tool = result.scalar_one_or_none()

                if db_tool:
                    for key, value in update_data.items():
                        setattr(db_tool, key, value)

                    # 更新最后提交时间
                    if repo_info.get("pushed_at"):
                        db_tool.last_commit_date = datetime.fromisoformat(
                            repo_info["pushed_at"].replace("Z", "+00:00")
                        )

                    await db.commit()

            # 5. 爬取官网内容 (可选，每10个工具爬取一次，避免过于频繁)
            crawled_description = None
            if homepage and tool.id % 10 == 0:
                try:
                    crawl_result = await crawl_website(homepage)
                    if crawl_result.get("description") and not crawl_result.get("error"):
                        crawled_description = crawl_result["description"][:500]  # 限制长度
                        # 更新翻译表的描述
                        async with async_session_maker() as db:
                            # 查找现有翻译
                            stmt = select(ToolTranslation).where(
                                ToolTranslation.tool_id == tool.id,
                                ToolTranslation.locale == "en"
                            )
                            result = await db.execute(stmt)
                            translation = result.scalar_one_or_none()

                            if translation and not translation.description:
                                translation.description = crawled_description
                                await db.commit()
                except Exception as e:
                    print(f"Failed to crawl website for tool {tool.id}: {e}")

            return {
                "tool_id": tool.id,
                "github_repo": tool.github_repo,
                "updated": bool(update_data),
                "stars": repo_info.get("stargazers_count", 0),
                "forks": repo_info.get("forks_count", 0),
                "version": version,
                "download_url": download_url,
                "official_url": homepage,
                "crawled_description": crawled_description,
                "error": None
            }

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"tool_id": tool.id, "github_repo": tool.github_repo, "error": "Repo not found"}
            elif e.response.status_code == 403:
                return {"tool_id": tool.id, "github_repo": tool.github_repo, "error": "Rate limited"}
            else:
                return {"tool_id": tool.id, "github_repo": tool.github_repo, "error": f"HTTP {e.response.status_code}"}

        except Exception as e:
            return {"tool_id": tool.id, "github_repo": tool.github_repo, "error": str(e)}

    async def sync_all_tools(self) -> Dict[str, Any]:
        """
        同步所有 GitHub 工具

        Returns:
            {
                "total": int,
                "success": int,
                "failed": int,
                "results": [...]
            }
        """
        async with async_session_maker() as db:
            # 获取所有 GitHub 工具
            stmt = select(Tool).where(
                Tool.github_repo.isnot(None),
                Tool.github_repo != "",
                Tool.status == "approved"
            )
            result = await db.execute(stmt)
            tools = result.scalars().all()

        total = len(tools)
        success = 0
        failed = 0
        results = []

        # 限流: 每批处理后等待
        batch_size = 10
        delay_between = 1.0  # 秒

        for i, tool in enumerate(tools):
            # 检查是否需要限流
            if settings.GITHUB_TOKEN is None:
                # 无 token 时增加延迟
                await asyncio.sleep(2.0)

            result = await self.sync_single_tool(tool)
            results.append(result)

            if result.get("error"):
                failed += 1
            else:
                success += 1

            # 批量延迟
            if (i + 1) % batch_size == 0:
                await asyncio.sleep(delay_between)

        self.sync_results = {
            "total": total,
            "success": success,
            "failed": failed,
            "results": results,
            "timestamp": datetime.utcnow().isoformat()
        }

        return self.sync_results

    def get_last_sync_results(self) -> Optional[Dict[str, Any]]:
        """获取上次同步结果"""
        return self.sync_results


# =====================================================
# 调度器管理
# =====================================================
class SchedulerManager:
    """调度器管理器"""

    def __init__(self):
        self.scheduler = None
        self.sync_service = GitHubSyncService()

    async def start(self):
        """启动调度器"""
        try:
            from apscheduler.schedulers.asyncio import AsyncIOScheduler
            from apscheduler.triggers.cron import CronTrigger

            # 启动时加载 URL 映射到缓存
            await self.sync_service.load_url_mappings_to_cache()

            self.scheduler = AsyncIOScheduler()

            # 每日凌晨 2 点执行
            self.scheduler.add_job(
                self.sync_service.sync_all_tools,
                CronTrigger(hour=2, minute=0),
                id="github_sync",
                name="GitHub Tools Sync",
                replace_existing=True
            )

            self.scheduler.start()
            print("GitHub sync scheduler started (runs daily at 2:00 AM)")

        except ImportError:
            print("APScheduler not installed, skipping scheduler")

    async def stop(self):
        """停止调度器"""
        if self.scheduler:
            self.scheduler.shutdown()
            print("GitHub sync scheduler stopped")

    async def run_now(self):
        """立即执行同步"""
        return await self.sync_service.sync_all_tools()


# 全局实例
scheduler_manager = SchedulerManager()
github_sync_service = GitHubSyncService()
