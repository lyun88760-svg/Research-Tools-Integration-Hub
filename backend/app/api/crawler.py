"""
爬虫管理 API
用于触发 GitHub 同步、爬取官网内容
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from typing import Optional
import asyncio

from app.core.security import TokenData, get_current_user
from app.api.dependencies import AdminGuard
from app.services.github_sync_service import scheduler_manager, github_sync_service
from app.services.website_crawler_service import crawl_website
from app.services.csdn_crawler_service import search_csdn_tutorials, get_csdn_article, fetch_csdn_tutorial, csdn_crawler_service

router = APIRouter(prefix="/api/admin/crawler", tags=["Admin - Crawler"])


# =====================================================
# Schemas
# =====================================================
class SyncResponse(BaseModel):
    """同步响应"""
    total: int
    success: int
    failed: int
    timestamp: str


class SyncStatusResponse(BaseModel):
    """同步状态响应"""
    running: bool
    last_sync: dict | None


class WebsiteCrawlRequest(BaseModel):
    """官网爬取请求"""
    url: str


class WebsiteCrawlResponse(BaseModel):
    """官网爬取响应"""
    url: str
    title: Optional[str]
    description: Optional[str]
    content: Optional[str]
    logo_url: Optional[str]
    error: Optional[str]


# =====================================================
# GitHub 同步 API
# =====================================================
@router.post("/sync/github", response_model=SyncResponse)
async def trigger_github_sync(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    手动触发 GitHub 同步任务 (仅管理员)

    立即同步所有工具的 GitHub 信息
    """
    try:
        result = await scheduler_manager.run_now()
        return SyncResponse(
            total=result["total"],
            success=result["success"],
            failed=result["failed"],
            timestamp=result["timestamp"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sync failed: {str(e)}"
        )


@router.get("/sync/status", response_model=SyncStatusResponse)
async def get_sync_status(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取同步状态 (仅管理员)
    """
    last_results = github_sync_service.get_last_sync_results()

    return SyncStatusResponse(
        running=False,  # 简化为同步执行
        last_sync=last_results
    )


@router.get("/sync/results")
async def get_sync_results(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取上次同步结果详情 (仅管理员)
    """
    results = github_sync_service.get_last_sync_results()

    if not results:
        return {
            "message": "No sync results available",
            "results": []
        }

    return results


# =====================================================
# 官网爬取 API
# =====================================================
@router.post("/website", response_model=WebsiteCrawlResponse)
async def crawl_website_endpoint(
    request: WebsiteCrawlRequest,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    爬取工具官网内容 (仅管理员)

    获取官网的标题、描述、主要内容和 Logo
    """
    result = await crawl_website(request.url)

    return WebsiteCrawlResponse(
        url=request.url,
        title=result.get("title"),
        description=result.get("description"),
        content=result.get("content"),
        logo_url=result.get("logo_url"),
        error=result.get("error")
    )


@router.post("/website/{tool_id}")
async def crawl_and_update_tool(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    爬取工具官网并自动更新数据库 (仅管理员)

    根据工具的 official_url 爬取内容并更新
    """
    from app.db.database import async_session_maker
    from app.models.tool import ToolTranslation
    from app.crud.crud import ToolCRUD
    from app.services.website_crawler_service import crawl_website

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.get_by_id(tool_id)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        if not tool.official_url:
            raise HTTPException(status_code=400, detail="Tool has no official_url")

        # 爬取官网
        result = await crawl_website(tool.official_url)

        if result.get("error"):
            return {
                "message": "Crawl failed",
                "error": result.get("error"),
                "tool_id": tool_id
            }

        # 更新工具信息
        if result.get("logo_url"):
            tool.logo_url = result.get("logo_url")

        # 更新翻译信息
        if result.get("title") or result.get("description"):
            # 查找或创建英文翻译
            from sqlalchemy import select
            stmt = select(ToolTranslation).where(
                ToolTranslation.tool_id == tool_id,
                ToolTranslation.locale == "en"
            )
            res = await db.execute(stmt)
            translation = res.scalar_one_or_none()

            if translation:
                if result.get("title"):
                    translation.name = result.get("title")
                if result.get("description"):
                    translation.description = result.get("description")
                if result.get("content"):
                    translation.tutorial_markdown = result.get("content")
            else:
                # 创建新的翻译
                translation = ToolTranslation(
                    tool_id=tool_id,
                    locale="en",
                    name=result.get("title") or tool.github_repo or "Untitled",
                    description=result.get("description"),
                    tutorial_markdown=result.get("content")
                )
                db.add(translation)

        await db.commit()

        return {
            "message": "Tool updated successfully",
            "tool_id": tool_id,
            "title": result.get("title"),
            "description": result.get("description"),
            "logo_url": result.get("logo_url")
        }


# =====================================================
# AI 自动摘要 API
# =====================================================
class AISummaryRequest(BaseModel):
    """AI 摘要请求"""
    github_repo: str
    locale: str = "zh"


class AISummaryResponse(BaseModel):
    """AI 摘要响应"""
    name: str
    description: str
    tags: list[str]


@router.post("/ai-summary", response_model=AISummaryResponse)
async def generate_ai_summary(
    request: AISummaryRequest,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    AI 自动摘要生成 (仅管理员)

    根据 GitHub 仓库的 README.md 自动生成精简的中文介绍
    """
    from app.core.config import settings

    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="OpenAI API key not configured"
        )

    try:
        import openai

        # 获取 GitHub README
        readme_url = f"https://api.github.com/repos/{request.github_repo}/readme"
        import httpx

        async with httpx.AsyncClient() as client:
            headers = {"Accept": "application/vnd.github.raw+json"}
            if settings.GITHUB_TOKEN:
                headers["Authorization"] = f"token {settings.GITHUB_TOKEN}"

            response = await client.get(readme_url, headers=headers, timeout=30.0)
            if response.status_code != 200:
                raise HTTPException(
                    status_code=400,
                    detail=f"Failed to fetch README: {response.status_code}"
                )

            readme_content = response.text[:8000]  # 限制内容长度

        # 调用 OpenAI 生成摘要
        client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_API_BASE)

        if request.locale == "zh":
            prompt = f"""请阅读以下 GitHub 项目的 README 内容，然后生成：
1. 项目名称（英文）
2. 200字以内的中文精简介绍
3. 3-5个关键词标签

README 内容：
{readme_content}

请用以下 JSON 格式返回：
{{"name": "项目名称", "description": "中文介绍", "tags": ["标签1", "标签2", "标签3"]}}"""
        else:
            prompt = f"""Read the following GitHub project README and generate:
1. Project name
2. A concise English description (within 200 words)
3. 3-5 keyword tags

README content:
{readme_content}

Return in JSON format:
{{"name": "Project Name", "description": "English description", "tags": ["tag1", "tag2", "tag3"]}}"""

        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant that summarizes GitHub projects."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )

        result_text = response.choices[0].message.content

        # 解析 JSON
        import json
        import re

        # 提取 JSON
        json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            return AISummaryResponse(
                name=result.get("name", ""),
                description=result.get("description", ""),
                tags=result.get("tags", [])
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to parse AI response"
            )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"AI summary generation failed: {str(e)}"
        )


# =====================================================
# GitHub README 获取 API
# =====================================================
@router.post("/github-readme/{tool_id}")
async def fetch_github_readme(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取 GitHub README 并保存为教程 (仅管理员)

    从 GitHub 仓库获取 README.md 内容并保存为工具教程
    """
    from app.db.database import async_session_maker
    from app.models.tool import ToolTranslation
    from app.crud.crud import ToolCRUD
    from sqlalchemy import select

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.get_by_id(tool_id)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        if not tool.github_repo:
            raise HTTPException(status_code=400, detail="Tool has no github_repo")

        # 获取 GitHub README
        readme_url = f"https://api.github.com/repos/{tool.github_repo}/readme"
        import httpx

        headers = {"Accept": "application/vnd.github.raw+json"}
        if settings.GITHUB_TOKEN:
            headers["Authorization"] = f"token {settings.GITHUB_TOKEN}"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(readme_url, headers=headers, timeout=30.0)
                if response.status_code != 200:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Failed to fetch README: {response.status_code}"
                    )

                readme_content = response.text

            # 查找或创建英文翻译
            stmt = select(ToolTranslation).where(
                ToolTranslation.tool_id == tool_id,
                ToolTranslation.locale == "en"
            )
            res = await db.execute(stmt)
            translation = res.scalar_one_or_none()

            if translation:
                translation.tutorial_markdown = readme_content
            else:
                # 创建新的翻译
                translation = ToolTranslation(
                    tool_id=tool_id,
                    locale="en",
                    name=tool.github_repo.split("/")[-1],
                    description="",
                    tutorial_markdown=readme_content
                )
                db.add(translation)

            await db.commit()

            return {
                "message": "README saved as tutorial",
                "tool_id": tool_id,
                "readme_length": len(readme_content)
            }

        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to fetch README: {str(e)}"
            )


# =====================================================
# CSDN 教程爬取 API
# =====================================================
class CSDNSearchRequest(BaseModel):
    """CSDN 搜索请求"""
    tool_name: str
    max_results: int = 5


class CSDNSearchResponse(BaseModel):
    """CSDN 搜索响应"""
    results: list
    total: int


@router.post("/csdn/search", response_model=CSDNSearchResponse)
async def search_csdn(
    request: CSDNSearchRequest,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    搜索 CSDN 教程 (仅管理员)

    根据工具名称搜索 CSDN 上的相关教程
    """
    results = await search_csdn_tutorials(request.tool_name, request.max_results)

    return CSDNSearchResponse(
        results=results,
        total=len(results)
    )


@router.post("/csdn/article")
async def get_csdn_article_endpoint(
    url: str,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取 CSDN 文章内容 (仅管理员)

    获取指定 CSDN 文章的详细内容
    """
    result = await get_csdn_article(url)

    return result


@router.post("/csdn/{tool_id:int}")
async def fetch_and_update_csdn_tutorial(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    爬取 CSDN 教程并更新工具 (仅管理员)

    根据工具名称搜索 CSDN 教程并保存到数据库
    """
    from app.db.database import async_session_maker
    from app.models.tool import ToolTranslation
    from app.crud.crud import ToolCRUD
    from sqlalchemy import select

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.get_by_id(tool_id)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        # 获取工具名称用于搜索
        tool_name = tool.github_repo.split("/")[-1] if tool.github_repo else f"Tool {tool_id}"

        # 从翻译表获取中文名
        stmt = select(ToolTranslation).where(
            ToolTranslation.tool_id == tool_id,
            ToolTranslation.locale == "zh"
        )
        res = await db.execute(stmt)
        translation = res.scalar_one_or_none()

        if translation and translation.name:
            search_name = translation.name
        else:
            # 使用英文名
            stmt = select(ToolTranslation).where(
                ToolTranslation.tool_id == tool_id,
                ToolTranslation.locale == "en"
            )
            res = await db.execute(stmt)
            en_translation = res.scalar_one_or_none()
            search_name = en_translation.name if en_translation else tool_name

        # 搜索 CSDN 教程
        tutorial = await fetch_csdn_tutorial(search_name)

        if not tutorial:
            return {
                "message": "No tutorial found",
                "tool_id": tool_id,
                "search_name": search_name
            }

        # 更新翻译表的教程内容
        # 查找或创建中文翻译
        stmt = select(ToolTranslation).where(
            ToolTranslation.tool_id == tool_id,
            ToolTranslation.locale == "zh"
        )
        res = await db.execute(stmt)
        zh_translation = res.scalar_one_or_none()

        # 构建教程内容
        tutorial_content = f"# {tutorial.get('title', search_name)}\n\n"
        if tutorial.get("description"):
            tutorial_content += f"{tutorial.get('description')}\n\n"
        if tutorial.get("content"):
            tutorial_content += f"---\n\n{tutorial.get('content')}"
        tutorial_content += f"\n\n---\n\n**来源**: [{tutorial.get('title', 'CSDN')}]({tutorial.get('url', '')})"

        if zh_translation:
            zh_translation.tutorial_markdown = tutorial_content
        else:
            # 创建新的中文翻译
            new_translation = ToolTranslation(
                tool_id=tool_id,
                locale="zh",
                name=search_name,
                description=tutorial.get("description", ""),
                tutorial_markdown=tutorial_content
            )
            db.add(new_translation)

        await db.commit()

        return {
            "message": "Tutorial updated from CSDN",
            "tool_id": tool_id,
            "title": tutorial.get("title"),
            "url": tutorial.get("url"),
            "content_length": len(tutorial_content)
        }


@router.post("/csdn/{tool_id:int}/both")
async def fetch_both_tutorials(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    爬取 CSDN 安装+使用教程并更新工具 (仅管理员)

    同时搜索安装教程和使用教程，分别保存链接和标题
    """
    from app.db.database import async_session_maker
    from app.models.tool import Tool, ToolTranslation
    from app.crud.crud import ToolCRUD
    from sqlalchemy import select

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.get_by_id(tool_id)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        # 获取工具名称用于搜索
        tool_name = tool.github_repo.split("/")[-1] if tool.github_repo else f"Tool {tool_id}"

        # 从翻译表获取中文名
        stmt = select(ToolTranslation).where(
            ToolTranslation.tool_id == tool_id,
            ToolTranslation.locale == "zh"
        )
        res = await db.execute(stmt)
        translation = res.scalar_one_or_none()

        if translation and translation.name:
            search_name = translation.name
        else:
            stmt = select(ToolTranslation).where(
                ToolTranslation.tool_id == tool_id,
                ToolTranslation.locale == "en"
            )
            res = await db.execute(stmt)
            en_translation = res.scalar_one_or_none()
            search_name = en_translation.name if en_translation else tool_name

        # 搜索安装和使用教程
        tutorials = await csdn_crawler_service.search_both_tutorials(search_name)

        # 更新工具的 CSDN 链接
        if tutorials.get("install"):
            tool.csdn_install_url = tutorials["install"].get("url")
            tool.csdn_install_title = tutorials["install"].get("title")

        if tutorials.get("usage"):
            tool.csdn_usage_url = tutorials["usage"].get("url")
            tool.csdn_usage_title = tutorials["usage"].get("title")

        await db.commit()

        return {
            "message": "CSDN tutorials updated",
            "tool_id": tool_id,
            "install": {
                "title": tool.csdn_install_title,
                "url": tool.csdn_install_url
            } if tool.csdn_install_url else None,
            "usage": {
                "title": tool.csdn_usage_title,
                "url": tool.csdn_usage_url
            } if tool.csdn_usage_url else None
        }


@router.post("/csdn/sync-all")
async def sync_all_csdn_tutorials(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    批量同步所有工具的 CSDN 教程 (仅管理员)

    为所有工具搜索并更新 CSDN 教程（每10个爬取一次，避免过于频繁）
    """
    from app.db.database import async_session_maker
    from app.models.tool import Tool, ToolTranslation
    from sqlalchemy import select

    async with async_session_maker() as db:
        # 获取所有已批准的工具
        stmt = select(Tool).where(Tool.status == "approved")
        result = await db.execute(stmt)
        tools = result.scalars().all()

    total = len(tools)
    success = 0
    failed = 0
    results = []

    for i, tool in enumerate(tools):
        # 每10个爬取一次，避免过于频繁
        if i % 10 != 0:
            continue

        try:
            tool_name = tool.github_repo.split("/")[-1] if tool.github_repo else f"Tool {tool.id}"

            # 获取翻译
            async with async_session_maker() as db:
                stmt = select(ToolTranslation).where(
                    ToolTranslation.tool_id == tool.id,
                    ToolTranslation.locale == "zh"
                )
                result = await db.execute(stmt)
                translation = result.scalar_one_or_none()

                search_name = translation.name if translation and translation.name else tool_name

            # 搜索教程
            tutorial = await fetch_csdn_tutorial(search_name)

            if tutorial:
                # 更新数据库
                async with async_session_maker() as db:
                    stmt = select(ToolTranslation).where(
                        ToolTranslation.tool_id == tool.id,
                        ToolTranslation.locale == "zh"
                    )
                    result = await db.execute(stmt)
                    zh_translation = result.scalar_one_or_none()

                    tutorial_content = f"# {tutorial.get('title', search_name)}\n\n"
                    if tutorial.get("description"):
                        tutorial_content += f"{tutorial.get('description')}\n\n"
                    if tutorial.get("content"):
                        tutorial_content += f"---\n\n{tutorial.get('content')}"
                    tutorial_content += f"\n\n---\n\n**来源**: [{tutorial.get('title', 'CSDN')}]({tutorial.get('url', '')})"

                    if zh_translation:
                        zh_translation.tutorial_markdown = tutorial_content
                    else:
                        new_translation = ToolTranslation(
                            tool_id=tool.id,
                            locale="zh",
                            name=search_name,
                            description=tutorial.get("description", ""),
                            tutorial_markdown=tutorial_content
                        )
                        db.add(new_translation)

                    await db.commit()

                success += 1
                results.append({
                    "tool_id": tool.id,
                    "title": tutorial.get("title"),
                    "url": tutorial.get("url"),
                    "status": "success"
                })
            else:
                results.append({
                    "tool_id": tool.id,
                    "status": "not_found"
                })

        except Exception as e:
            failed += 1
            results.append({
                "tool_id": tool.id,
                "status": "error",
                "error": str(e)
            })

        # 延迟避免请求过快
        await asyncio.sleep(2)

    return {
        "message": "CSDN sync completed",
        "total": total,
        "processed": success + failed,
        "success": success,
        "failed": failed,
        "results": results
    }
