"""
工具管理 API
包含 CRUD、搜索、GitHub 同步接口
"""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, status, Header, Query, Request
from typing import Optional, List

from app.db.database import get_db, async_session_maker
from app.crud.crud import ToolCRUD, CategoryCRUD, get_locale_from_header
from app.schemas.schemas import (
    ToolCreate,
    ToolUpdate,
    ToolDetailResponse,
    ToolListItem,
    ToolListResponse,
    ToolMetadataResponse,
    CategoryResponse,
    SearchQuery,
    SearchResponse,
    SearchResult,
    AdvancedSearchQuery,
    AdvancedSearchResponse,
    AdvancedSearchResult,
)
from app.core.security import get_current_user, TokenData
from app.api.dependencies import AdminGuard
from app.services.embedding_service import embedding_service
from app.services.github_sync_service import github_sync_service
from app.services.meilisearch_service import meilisearch_service

router = APIRouter(prefix="/api/tools", tags=["Tools"])


# =====================================================
# 公开接口
# =====================================================
@router.get("", response_model=ToolListResponse)
async def list_tools(
    category: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    sort: Optional[str] = Query(None, description="Sort field (created_at, github_stars, view_count, rating_count)"),
    order: str = Query("desc"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    page_size: Optional[int] = Query(None, description="Alias for limit"),
    # Frontend compatibility: accept sort_by instead of sort
    sort_by: Optional[str] = Query(None, description="Alias for sort (stars -> github_stars, rating -> rating_count)"),
    sort_order: Optional[str] = Query(None, description="Alias for order"),
    status: str = Query("approved"),
    q: Optional[str] = Query(None, description="Search query (searches name, description, tags)"),
    accept_language: Optional[str] = Header(None),
):
    """
    获取工具列表

    根据 Accept-Language 返回对应翻译
    """
    locale = get_locale_from_header(accept_language)
    effective_limit = page_size if page_size is not None else limit

    # Map frontend sort_by to backend sort field
    sort_mapping = {
        'stars': 'github_stars',
        'rating': 'rating_count',
        'view_count': 'view_count',
        'created_at': 'created_at',
    }
    effective_sort = sort_by if sort_by else (sort if sort else 'created_at')
    effective_sort = sort_mapping.get(effective_sort, effective_sort)

    # Use sort_order if provided, otherwise use order
    effective_order = sort_order if sort_order else order

    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tools, total = await crud.list_tools(
            locale=locale,
            category_slug=category,
            category_id=category_id,
            sort=effective_sort,
            order=effective_order,
            page=page,
            limit=effective_limit,
            status=status,
            search=q
        )

    # 转换为响应格式
    tool_items = []
    for tool in tools:
        translation = getattr(tool, '_translation', None)
        tool_items.append(ToolListItem(
            id=tool.id,
            category_id=tool.category_id,
            github_repo=tool.github_repo,
            official_url=tool.official_url,
            logo_url=tool.logo_url,
            programming_language=tool.programming_language,
            current_version=tool.current_version,
            github_stars=tool.github_stars,
            github_forks=tool.github_forks or 0,
            view_count=tool.view_count,
            rating_count=tool.rating_count,
            rating_sum=tool.rating_sum,
            is_featured=tool.is_featured,
            is_verified=tool.is_verified,
            status=tool.status,
            created_at=tool.created_at,
            updated_at=tool.updated_at,
            name=translation.name if translation else f"Tool {tool.id}",
            description=translation.description if translation else None,
            tags=translation.tags if translation else None,
            rating_avg=tool.rating_avg
        ))

    return ToolListResponse(
        tools=tool_items,
        total=total,
        page=page,
        limit=effective_limit,
        pages=(total + effective_limit - 1) // effective_limit
    )


@router.get("/{tool_id}", response_model=ToolDetailResponse)
async def get_tool_detail(
    tool_id: int,
    request: Request,
    accept_language: Optional[str] = Header(None),
):
    """获取工具详情"""
    preferred_locales = ["en", "zh"]
    if accept_language:
        lang = get_locale_from_header(accept_language)
        preferred_locales = [lang, "en"]

    # Use raw SQL with async thread pool to avoid blocking event loop
    import sqlite3
    import os
    db_path = os.environ.get("DATABASE_URL", "data/research_tools.db").replace("sqlite+aiosqlite:///", "")

    def fetch_tool_data():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            tool_row = conn.execute("SELECT * FROM tools WHERE id = ?", (tool_id,)).fetchone()
            if not tool_row:
                return None, None
            tool_row = dict(tool_row)
            trans_rows = conn.execute(
                "SELECT * FROM tool_translations WHERE tool_id = ?",
                (tool_id,)
            ).fetchall()
            # Update view count (fire-and-forget within same connection)
            new_view_count = (tool_row['view_count'] or 0) + 1
            conn.execute(
                "UPDATE tools SET view_count = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (new_view_count, tool_id)
            )
            conn.commit()
            return tool_row, [dict(t) for t in trans_rows], new_view_count
        finally:
            conn.close()

    tool_row, trans_rows, new_view_count = await asyncio.to_thread(fetch_tool_data)

    if not tool_row:
        raise HTTPException(status_code=404, detail="Tool not found")

    # Build translations data
    translations_data = {}
    for t in trans_rows:
        translations_data[t['locale']] = t

    en_t = translations_data.get("en")
    zh_t = translations_data.get("zh")

    # Calculate rating_avg
    rating_count = tool_row['rating_count'] or 0
    rating_sum = tool_row['rating_sum'] or 0
    rating_avg = rating_sum / rating_count if rating_count > 0 else 0.0

    # Build share URL (prefer X-Forwarded-Host/Origin for correct frontend URL)
    forward_host = request.headers.get('X-Forwarded-Host') or request.headers.get('Origin')
    if forward_host:
        proto = request.headers.get('X-Forwarded-Proto', 'http')
        share_url = f"{proto}://{forward_host}/tools/{tool_row['id']}"
    else:
        share_url = f"{request.url.scheme}://{request.url.netloc}/tools/{tool_row['id']}"

    # Build response
    response = ToolDetailResponse(
        id=tool_row['id'],
        category_id=tool_row['category_id'],
        github_repo=tool_row['github_repo'],
        official_url=tool_row['official_url'],
        download_url=tool_row['download_url'],
        logo_url=tool_row['logo_url'],
        programming_language=tool_row['programming_language'],
        license=tool_row['license'],
        current_version=tool_row['current_version'],
        github_stars=tool_row['github_stars'] or 0,
        github_forks=tool_row['github_forks'] or 0,
        github_watchers=tool_row['github_watchers'] or 0,
        download_count=tool_row['download_count'] or 0,
        view_count=new_view_count,
        rating_count=rating_count,
        rating_sum=rating_sum,
        is_featured=bool(tool_row['is_featured']),
        is_verified=bool(tool_row['is_verified']),
        status=tool_row['status'],
        created_by=tool_row['created_by'],
        approved_by=tool_row['approved_by'],
        created_at=tool_row['created_at'],
        updated_at=tool_row['updated_at'],
        rating_avg=rating_avg,
        # CSDN 教程链接
        csdn_install_url=tool_row.get('csdn_install_url'),
        csdn_usage_url=tool_row.get('csdn_usage_url'),
        csdn_install_title=tool_row.get('csdn_install_title'),
        csdn_usage_title=tool_row.get('csdn_usage_title'),
        name_en=en_t['name'] if en_t else None,
        name_zh=zh_t['name'] if zh_t else None,
        description_en=en_t['description'] if en_t else None,
        description_zh=zh_t['description'] if zh_t else None,
        tutorial_markdown_en=en_t['tutorial_markdown'] if en_t else None,
        tutorial_markdown_zh=zh_t['tutorial_markdown'] if zh_t else None,
        tags_en=en_t['tags'] if en_t else None,
        tags_zh=zh_t['tags'] if zh_t else None,
        # 分享链接
        share_url=share_url,
    )

    return response


# =====================================================
# 分类接口
# =====================================================
@router.get("/categories/all", response_model=List[CategoryResponse])
async def get_categories():
    """获取所有分类"""
    async with async_session_maker() as db:
        crud = CategoryCRUD(db)
        categories = await crud.get_all()
        return categories


# =====================================================
# 搜索接口 (向量搜索)
# =====================================================
@router.post("/search", response_model=SearchResponse)
async def semantic_search(request: SearchQuery):
    """语义搜索工具"""
    try:
        results = embedding_service.search(
            query=request.query,
            top_k=request.top_k,
            category_id=request.category_id
        )

        search_results = [
            SearchResult(
                tool_id=r['tool_id'],
                tool_name=r['tool_name'],
                tool_name_zh=None,
                description=r.get('description', ''),
                description_zh=None,
                category_name='',
                category_name_zh='',
                github_repo=r.get('github_repo'),
                github_stars=r.get('github_stars', 0),
                current_version=r.get('current_version'),
                similarity_score=r.get('similarity_score', 0),
                summary=r.get('description', '')
            )
            for r in results
        ]

        return SearchResponse(
            results=search_results,
            query=request.query,
            total=len(search_results)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


# =====================================================
# 高级搜索接口 (Meilisearch)
# =====================================================
@router.post("/search/advanced", response_model=AdvancedSearchResponse)
async def advanced_search(request: AdvancedSearchQuery):
    """
    高级全文搜索

    支持：
    - 搜索词高亮
    - 搜索建议/补全（autocomplete）
    - 分类 + 多标签组合过滤
    - 排序（stars / rating / recent / relevance）
    """
    try:
        # 构建排序规则
        sort_rules: Optional[list] = None
        if request.sort == 'stars':
            sort_rules = ['github_stars:desc']
        elif request.sort == 'rating':
            sort_rules = ['rating_avg:desc']
        elif request.sort == 'recent':
            sort_rules = ['created_at:desc']
        # relevance：不指定排序，让 Meilisearch 按相关性评分

        # 构建过滤器
        filter_parts: list = []
        if request.category_id is not None:
            filter_parts.append(f'category_id = {request.category_id}')
        if request.programming_language:
            filter_parts.append(f'programming_language = "{request.programming_language}"')
        if request.is_featured is not None:
            filter_parts.append(f'is_featured = {str(request.is_featured).lower()}')
        if request.is_verified is not None:
            filter_parts.append(f'is_verified = {str(request.is_verified).lower()}')

        filter_str = ' AND '.join(filter_parts) if filter_parts else None

        # 计算分页
        offset = (request.page - 1) * request.limit

        # 执行搜索（带高亮）
        search_results = await meilisearch_service.search(
            query=request.query,
            limit=request.limit,
            offset=offset,
            sort=sort_rules,
            filters=filter_str,
        )

        # 获取搜索建议（autocomplete）
        suggestions: list = []
        if request.query:
            suggestions = await meilisearch_service.get_suggestions(
                query=request.query,
                limit=5,
            )

        hits = search_results.get('hits', [])
        total = search_results.get('estimatedTotalHits', 0)

        # 转换结果
        results_list = []
        for hit in hits:
            _formatted = hit.get('_formatted', {})
            highlighted = {
                'name': _formatted.get('name') or _formatted.get('name_zh'),
                'description': _formatted.get('description') or _formatted.get('description_zh'),
            }

            results_list.append(AdvancedSearchResult(
                id=hit.get('id', 0),
                name=hit.get('name', ''),
                name_zh=hit.get('name_zh'),
                description=hit.get('description', ''),
                description_zh=hit.get('description_zh'),
                tags=hit.get('tags'),
                tags_zh=hit.get('tags_zh'),
                category_id=hit.get('category_id'),
                category_name=hit.get('category_name'),
                category_name_zh=hit.get('category_name_zh'),
                logo_url=hit.get('logo_url'),
                github_repo=hit.get('github_repo'),
                official_url=hit.get('official_url'),
                programming_language=hit.get('programming_language'),
                current_version=hit.get('current_version'),
                github_stars=hit.get('github_stars', 0),
                view_count=hit.get('view_count', 0),
                rating_avg=hit.get('rating_avg', 0.0),
                is_featured=hit.get('is_featured', False),
                is_verified=hit.get('is_verified', False),
                _highlighted=highlighted if any(highlighted.values()) else None,
            ))

        return AdvancedSearchResponse(
            results=results_list,
            query=request.query,
            suggestions=suggestions,
            total=total,
            page=request.page,
            limit=request.limit,
            pages=(total + request.limit - 1) // request.limit if total > 0 else 0,
            processing_time_ms=search_results.get('processingTimeMs', 0),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Advanced search error: {str(e)}")


@router.get("/search/suggestions")
async def search_suggestions(q: str = Query(..., min_length=1)):
    """
    获取搜索建议（用于 autocomplete）

    返回与输入前缀匹配的工具名称列表
    """
    try:
        suggestions = await meilisearch_service.get_suggestions(query=q, limit=8)
        return {"suggestions": suggestions}
    except Exception as e:
        return {"suggestions": []}


# =====================================================
# 管理员接口
# =====================================================
@router.post("", response_model=ToolMetadataResponse, status_code=status.HTTP_201_CREATED)
async def create_tool(
    tool_data: ToolCreate,
    current_user: TokenData = Depends(AdminGuard)
):
    """创建工具 (仅管理员)"""
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.create(tool_data, current_user.user_id)

        # 创建向量索引
        if tool.translations:
            for t in tool.translations:
                if t.locale == "en":
                    import json
                    tags = json.loads(t.tags) if t.tags else []
                    embedding_service.index_tool(
                        tool.id,
                        t.name,
                        t.description or "",
                        tags
                    )
                    break

        return tool


@router.put("/{tool_id}", response_model=ToolMetadataResponse)
async def update_tool(
    tool_id: int,
    tool_data: ToolUpdate,
    current_user: TokenData = Depends(AdminGuard)
):
    """更新工具 (仅管理员)"""
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        tool = await crud.update(tool_id, tool_data)

        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")

        return tool


@router.post("/{tool_id}/view")
async def increment_tool_view(tool_id: int):
    """增加工具点击量"""
    import sqlite3
    import os
    db_path = os.environ.get("DATABASE_URL", "data/research_tools.db").replace("sqlite+aiosqlite:///", "")

    def do_update():
        conn = sqlite3.connect(db_path)
        try:
            conn.execute("UPDATE tools SET view_count = view_count + 1 WHERE id = ?", (tool_id,))
            conn.commit()
        finally:
            conn.close()

    await asyncio.to_thread(do_update)
    return {"status": "success", "message": "View count incremented"}


@router.delete("/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tool(
    tool_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """删除工具 (仅管理员)"""
    async with async_session_maker() as db:
        crud = ToolCRUD(db)
        success = await crud.delete(tool_id)

        if not success:
            raise HTTPException(status_code=404, detail="Tool not found")

        # 删除向量
        embedding_service.delete_tool_embedding(tool_id)

        return None


# =====================================================
# GitHub 同步接口
# =====================================================
@router.post("/sync/github")
async def trigger_github_sync(current_user: TokenData = Depends(AdminGuard)):
    """手动触发 GitHub 同步"""
    result = await github_sync_service.sync_all_tools()
    return result
