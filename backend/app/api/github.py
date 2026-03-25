"""
GitHub API 路由
用于获取仓库信息、最新版本、Stars 等
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
import httpx
from app.core.config import settings

router = APIRouter(prefix="/api/github", tags=["GitHub"])

GITHUB_API_BASE = "https://api.github.com"


class GitHubRelease(BaseModel):
    tag_name: str
    name: Optional[str]
    published_at: Optional[str]
    html_url: str
    zipball_url: str
    tarball_url: str
    body: Optional[str]


class GitHubRepoInfo(BaseModel):
    full_name: str
    name: str
    description: Optional[str]
    html_url: str
    stargazers_count: int
    forks_count: int
    watchers_count: int
    language: Optional[str]
    license: Optional[dict]
    topics: List[str]
    created_at: str
    updated_at: str
    pushed_at: str
    default_branch: str


class GitHubVersionResponse(BaseModel):
    repo_info: GitHubRepoInfo
    latest_release: Optional[GitHubRelease]
    latest_tag: Optional[str]


def get_github_headers() -> dict:
    """获取 GitHub API 请求头"""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return headers


@router.get("/repo/{owner}/{repo}", response_model=GitHubVersionResponse)
async def get_repo_info(
    owner: str,
    repo: str,
    include_release: bool = True
):
    """
    获取 GitHub 仓库信息及最新版本

    - **owner**: 仓库所有者
    - **repo**: 仓库名称
    - **include_release**: 是否包含最新 Release 信息
    """
    async with httpx.AsyncClient(timeout=30.0) as client:

        # 1. 获取仓库基本信息
        repo_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
        repo_response = await client.get(repo_url, headers=get_github_headers())

        if repo_response.status_code == 404:
            raise HTTPException(status_code=404, detail="Repository not found")

        if repo_response.status_code == 403:
            raise HTTPException(status_code=403, detail="API rate limit exceeded")

        if repo_response.status_code != 200:
            raise HTTPException(status_code=repo_response.status_code, detail="GitHub API error")

        repo_data = repo_response.json()
        repo_info = GitHubRepoInfo(
            full_name=repo_data["full_name"],
            name=repo_data["name"],
            description=repo_data["description"],
            html_url=repo_data["html_url"],
            stargazers_count=repo_data["stargazers_count"],
            forks_count=repo_data["forks_count"],
            watchers_count=repo_data["watchers_count"],
            language=repo_data["language"],
            license=repo_data["license"],
            topics=repo_data.get("topics", []),
            created_at=repo_data["created_at"],
            updated_at=repo_data["updated_at"],
            pushed_at=repo_data["pushed_at"],
            default_branch=repo_data["default_branch"]
        )

        # 2. 获取最新 Release (如果需要)
        latest_release = None
        latest_tag = None

        if include_release:
            release_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/releases/latest"
            release_response = await client.get(release_url, headers=get_github_headers())

            if release_response.status_code == 200:
                release_data = release_response.json()
                latest_release = GitHubRelease(
                    tag_name=release_data["tag_name"],
                    name=release_data.get("name"),
                    published_at=release_data.get("published_at"),
                    html_url=release_data["html_url"],
                    zipball_url=release_data["zipball_url"],
                    tarball_url=release_data["tarball_url"],
                    body=release_data.get("body")
                )
                latest_tag = release_data["tag_name"]
            else:
                # 如果没有 Release，尝试获取最新 Tag
                tags_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/tags?per_page=1"
                tags_response = await client.get(tags_url, headers=get_github_headers())
                if tags_response.status_code == 200:
                    tags_data = tags_response.json()
                    if tags_data:
                        latest_tag = tags_data[0]["name"]

        return GitHubVersionResponse(
            repo_info=repo_info,
            latest_release=latest_release,
            latest_tag=latest_tag
        )


@router.get("/releases/{owner}/{repo}")
async def get_repo_releases(
    owner: str,
    repo: str,
    per_page: int = Query(default=10, le=100),
    page: int = Query(default=1, ge=1)
) -> List[GitHubRelease]:
    """
    获取仓库的所有 Release

    - **owner**: 仓库所有者
    - **repo**: 仓库名称
    - **per_page**: 每页数量 (最大100)
    - **page**: 页码
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/releases"
        params = {"per_page": per_page, "page": page}

        response = await client.get(url, headers=get_github_headers(), params=params)

        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Repository not found")

        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="GitHub API error")

        releases_data = response.json()

        return [
            GitHubRelease(
                tag_name=item["tag_name"],
                name=item.get("name"),
                published_at=item.get("published_at"),
                html_url=item["html_url"],
                zipball_url=item["zipball_url"],
                tarball_url=item["tarball_url"],
                body=item.get("body")
            )
            for item in releases_data
        ]


@router.get("/tags/{owner}/{repo}")
async def get_repo_tags(
    owner: str,
    repo: str,
    per_page: int = Query(default=30, le=100)
) -> List[dict]:
    """
    获取仓库的所有 Tag

    - **owner**: 仓库所有者
    - **repo**: 仓库名称
    - **per_page**: 每页数量 (最大100)
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/tags"
        params = {"per_page": per_page}

        response = await client.get(url, headers=get_github_headers(), params=params)

        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Repository not found")

        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="GitHub API error")

        return response.json()
