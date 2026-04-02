"""
RAG API 路由
提供语义搜索和 AI 推荐功能
"""
import asyncio
import json
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from typing import Optional, List, Dict
from pydantic import BaseModel
from sqlalchemy import select

from app.services.rag_service import (
    RAGService,
    SearchResult,
    RecommendationRequest,
    RecommendationResponse,
    recommendation_cache,
    get_setting_from_db as rag_get_setting_from_db
)
from app.services.llm_service import LLMService
from app.core.config import settings
from app.db.database import async_session_maker
from app.models.system import SystemSetting

router = APIRouter(prefix="/api/rag", tags=["AI Recommendation"])


async def get_api_key_from_db() -> Optional[str]:
    """从数据库获取 API Key"""
    async with async_session_maker() as db:
        stmt = select(SystemSetting).where(SystemSetting.key == "OPENAI_API_KEY")
        result = await db.execute(stmt)
        setting = result.scalar_one_or_none()
        return setting.value if setting else None


async def get_llm_config_from_db() -> Dict:
    """从数据库获取 LLM 配置"""
    provider = await rag_get_setting_from_db("LLM_PROVIDER") or "deepseek"
    api_key = await rag_get_setting_from_db("LLM_API_KEY")
    if not api_key:
        api_key = await get_api_key_from_db()
    if not api_key:
        api_key = settings.OPENAI_API_KEY
    api_base = await rag_get_setting_from_db("LLM_API_BASE")
    model = await rag_get_setting_from_db("LLM_MODEL")
    return {
        "provider_type": provider,
        "api_key": api_key,
        "api_base": api_base,
        "default_model": model
    }


# =====================================================
# 请求/响应模型
# =====================================================
class SearchQuery(BaseModel):
    query: str
    top_k: int = 5
    category_id: Optional[int] = None
    include_explanation: bool = True


class SearchResponse(BaseModel):
    results: List[SearchResult]
    query: str
    total: int
    explanation: Optional[str] = None


class AIChatRequest(BaseModel):
    message: str
    tool_ids: Optional[List[int]] = None


class AIChatResponse(BaseModel):
    response: str
    tool_ids: List[int] = []
    tools: List[SearchResult] = []


# =====================================================
# 依赖注入
# =====================================================
def get_rag_service() -> RAGService:
    """获取 RAG 服务实例"""
    return RAGService()


# =====================================================
# API 端点
# =====================================================
@router.post("/search", response_model=SearchResponse)
async def semantic_search(
    request: SearchQuery,
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    语义搜索工具

    基于用户输入的自然语言查询，使用向量相似度搜索匹配相关工具。

    请求体:
    - **query**: 搜索查询 (例如: "高性能内存分配器")
    - **top_k**: 返回结果数量 (默认5)
    - **category_id**: 可选，限制分类
    - **include_explanation**: 是否包含 AI 生成的解释
    """
    if not request.query or len(request.query.strip()) < 2:
        raise HTTPException(
            status_code=400,
            detail="Query must be at least 2 characters"
        )

    # 检查缓存
    if recommendation_cache:
        cached_results = await recommendation_cache.get(
            request.query,
            {"category_id": request.category_id}
        )
        if cached_results:
            return SearchResponse(
                results=[SearchResult(**r) for r in cached_results],
                query=request.query,
                total=len(cached_results)
            )

    # 执行搜索
    try:
        async with async_session_maker() as db:
            results = await rag_service.search_tools(
                query=request.query,
                top_k=request.top_k,
                category_id=request.category_id,
                db=db
            )

            # 生成推荐解释
            explanation = None
            if request.include_explanation and results:
                explanation = await rag_service.generate_recommendation_text(
                    request.query,
                    results
                )

            # 缓存结果
            if recommendation_cache and results:
                await recommendation_cache.set(
                    request.query,
                    [r.model_dump() for r in results],
                    {"category_id": request.category_id}
                )

            return SearchResponse(
                results=results,
                query=request.query,
                total=len(results),
                explanation=explanation
            )

    except ValueError as e:
        raise HTTPException(
            status_code=503,
            detail=f"AI service not available: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search error: {str(e)}"
        )


@router.get("/search", response_model=SearchResponse)
async def semantic_search_get(
    q: str = Query(..., description="Search query", min_length=2),
    top_k: int = Query(5, ge=1, le=20),
    category_id: Optional[int] = Query(None),
    include_explanation: bool = Query(True)
):
    """
    GET 版本的语义搜索

    - **q**: 搜索查询
    - **top_k**: 返回结果数量
    - **category_id**: 分类ID过滤
    - **include_explanation**: 是否包含AI解释
    """
    request = SearchQuery(
        query=q,
        top_k=top_k,
        category_id=category_id,
        include_explanation=include_explanation
    )

    rag_service = get_rag_service()
    return await semantic_search(request, rag_service)


@router.get("/suggestions")
async def get_search_suggestions(
    q: str = Query(..., min_length=1),
    limit: int = Query(5, ge=1, le=10)
):
    """
    获取搜索建议

    根据输入返回相关的搜索建议（用于搜索框自动补全）
    """
    # 模拟建议数据
    suggestions = [
        f"{q} tools",
        f"{q} library",
        f"{q} framework",
        f"{q} performance",
        f"{q} optimization"
    ]

    return {
        "query": q,
        "suggestions": suggestions[:limit]
    }


@router.post("/chat", response_model=AIChatResponse)
async def ai_chat(
    request: AIChatRequest,
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    AI 对话式推荐

    用户可以用自然语言描述需求，AI 返回推荐工具列表。

    请求体:
    - **message**: 用户消息
    - **tool_ids**: 可选，指定参考的工具ID列表
    """
    api_key = await get_api_key_from_db()
    if not api_key:
        api_key = settings.OPENAI_API_KEY
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="AI chat not configured. Please set OpenAI API Key in Admin > Settings > AI Settings"
        )

    # 搜索相关工具
    async with async_session_maker() as db:
        results = await rag_service.search_tools(
            query=request.message,
            top_k=5,
            db=db
        )

        # 生成对话响应（注入平台知识）
        explanation = await rag_service.generate_recommendation_text(
            request.message,
            results,
            db=db
        )

        return AIChatResponse(
            response=explanation,
            tool_ids=[r.tool_id for r in results],
            tools=results
        )


@router.post("/chat/stream")
async def ai_chat_stream(
    request: AIChatRequest,
    rag_service: RAGService = Depends(get_rag_service)
):
    """
    AI 对话式推荐 (流式响应)

    使用 Server-Sent Events (SSE) 实现打字机效果

    请求体:
    - **message**: 用户消息
    - **tool_ids**: 可选，指定参考的工具ID列表
    """
    async def generate():
        """生成 SSE 流式响应"""
        # 1. 发送思考状态 - 检索中
        yield f"event: thinking\ndata: {json.dumps({'step': 'retrieval', 'content': '正在检索相关工具...'})}\n\n"

        # 2. 执行检索和获取平台知识
        async with async_session_maker() as db:
            results = await rag_service.search_tools(
                query=request.message,
                top_k=5,
                db=db
            )
            # 获取平台知识作为上下文
            platform_knowledge = await rag_service.build_platform_knowledge(db)

        # 3. 发送工具列表
        tools_data = [r.model_dump() for r in results]
        yield f"event: tools\ndata: {json.dumps({'tools': tools_data})}\n\n"

        # 4. 检查 API Key
        config = await get_llm_config_from_db()
        if not config.get("api_key"):
            # 无 API key 时使用简单回复
            yield f"event: thinking\ndata: {json.dumps({'step': 'reasoning', 'content': '正在生成回复...'})}\n\n"
            simple_response = rag_service._generate_simple_recommendation(request.message, results)
            for char in simple_response:
                yield f"event: message\ndata: {json.dumps({'content': char})}\n\n"
                await asyncio.sleep(0.02)
            yield f"event: done\ndata: {json.dumps({})}\n\n"
            return

        # 5. 发送思考状态 - 生成回复
        yield f"event: thinking\ndata: {json.dumps({'step': 'reasoning', 'content': '正在分析需求...'})}\n\n"

        # 6. 获取 LLM 配置并调用
        try:
            llm_service = LLMService(**config)

            # 构建上下文（包含平台知识和搜索结果）
            results_context = "\n".join([
                f"- {t.tool_name}: {t.description}"
                for t in results
            ])

            if platform_knowledge:
                system_prompt = f"""You are a helpful research tools recommendation assistant for a Chinese computer science research tools platform.

Here is the complete knowledge base of our platform:

{platform_knowledge}

---

Based on the user's request, recommend the most relevant tools from the collection above."""
                user_prompt = f"""User question: {request.message}

The following tools are most relevant to this query:

{results_context}

Please provide a recommendation explanation. If the query is in Chinese, respond in Chinese."""
            else:
                system_prompt = "You are a helpful research tools recommendation assistant."
                user_prompt = f"""Based on the user's request: "{request.message}"

The following tools from our research tools collection are recommended:

{results_context}

Please provide a brief recommendation explanation in natural language."""

            # 流式生成回复
            async for chunk in llm_service.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                stream=True
            ):
                yield f"event: message\ndata: {json.dumps({'content': chunk})}\n\n"

        except Exception as e:
            print(f"LLM streaming error: {e}")
            # 回退到简单回复
            simple_response = rag_service._generate_simple_recommendation(request.message, results)
            for char in simple_response:
                yield f"event: message\ndata: {json.dumps({'content': char})}\n\n"
                await asyncio.sleep(0.02)

        # 7. 完成
        yield f"event: done\ndata: {json.dumps({})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/reindex")
async def reindex_vectors(
    batch_size: int = Query(50, ge=10, le=100),
    admin_token: str = Query(..., description="Admin token for authorization")
):
    """
    重新索引所有工具向量 (管理接口)

    需要管理员认证
    """
    # TODO: 添加管理员认证
    if admin_token != settings.SECRET_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # 这里需要注入 db session
    # 暂时返回占位响应
    return {
        "status": "pending",
        "message": "Vector reindexing is a long-running task"
    }


@router.get("/health")
async def rag_health_check():
    """RAG 服务健康检查"""
    # Check both database and config for API key
    api_key = await get_api_key_from_db()
    if not api_key:
        api_key = settings.OPENAI_API_KEY

    status = {
        "openai_configured": bool(api_key),
        "embedding_model": settings.EMBEDDING_MODEL,
        "cache_enabled": recommendation_cache is not None
    }

    if not api_key:
        status["status"] = "limited"
        status["message"] = "AI features limited: no OpenAI API key. Please set it in Admin > Settings > AI Settings"
    else:
        status["status"] = "healthy"
        status["message"] = "RAG service ready"

    return status
