"""
统一中间件
集成日志、速率限制、请求跟踪等功能
"""

import time
import uuid
from typing import Callable
from fastapi import Request, Response
from fastapi.middleware import Middleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.core.logging import log_api_request, log_error
from app.core.rate_limit import rate_limit_middleware, API_RATE_LIMITS



def add_middleware(app):
    """
    添加所有中间件到应用

    Args:
        app: FastAPI应用实例
    """
    # 1. CORS中间件
    app.add_middleware(
        CORSMiddleware,
        # 明确列出本地开发常用来源，避免带凭证请求时的跨域兼容问题
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3001",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 2. Gzip压缩
    app.add_middleware(
        GZipMiddleware,
        minimum_size=1000,  # 只压缩大于1KB的响应
    )

    # 3. 日志和请求跟踪中间件
    @app.middleware("http")
    async def logging_middleware(request: Request, call_next: Callable):
        """日志中间件 - 记录所有请求"""
        # 生成请求ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # 将 request_id 设置到 contextvars 中，以便在任何地方的日志中获取
        from app.core.logging import request_id_ctx_var
        token = request_id_ctx_var.set(request_id)

        # 记录请求开始时间
        start_time = time.time()

        # 获取客户端信息
        client_ip = (
            request.headers.get("X-Real-IP") or
            request.headers.get("X-Forwarded-For", "").split(",")[0] or
            (request.client.host if request.client else "unknown")
        )

        # 尝试获取用户信息（不阻塞请求）
        try:
            user = await get_current_user_optional(request)
            if user:
                request.state.user = user
        except:
            pass

        # 调用下一个中间件/路由
        try:
            response = await call_next(request)

            # 计算处理时间
            process_time = time.time() - start_time

            # 添加请求ID到响应头
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}"

            # 记录API请求
            user_id = None
            if hasattr(request.state, "user"):
                user = request.state.user
                if hasattr(user, "user_id"):
                    user_id = user.user_id
                elif isinstance(user, dict):
                    user_id = user.get("user_id")
            log_api_request(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                response_time=process_time,
                user_id=user_id,
                client_ip=client_ip
            )

            return response

        except Exception as e:
            # 记录错误
            process_time = time.time() - start_time
            user_id = None
            if hasattr(request.state, "user"):
                user = request.state.user
                if hasattr(user, "user_id"):
                    user_id = user.user_id
                elif isinstance(user, dict):
                    user_id = user.get("user_id")

            log_error(
                error=e,
                context={
                    "request_id": request_id,
                    "path": request.url.path,
                    "method": request.method,
                    "client_ip": client_ip,
                    "process_time": process_time
                },
                user_id=user_id
            )

            # 重新抛出异常，让全局异常处理器处理
            raise

    # 4. 速率限制中间件
    @app.middleware("http")
    async def rate_limit_wrapper(request: Request, call_next: Callable):
        """速率限制中间件包装器"""
        return await rate_limit_middleware(
            request=request,
            call_next=call_next,
            default_limit=100,
            default_window=60,
            api_limits=API_RATE_LIMITS
        )

    # 5. 安全头中间件
    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next: Callable):
        """安全头中间件 - 添加安全相关的HTTP头"""
        response = await call_next(request)

        # 添加安全头
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # 如果是HTTPS，添加HSTS头（开发环境不需要）
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response

    # 6. 健康检查跳过中间件
    @app.middleware("http")
    async def health_check_middleware(request: Request, call_next: Callable):
        """健康检查端点跳过某些中间件"""
        # 健康检查不需要速率限制和详细日志
        if request.url.path in ["/health", "/api/health"]:
            return await call_next(request)
        return await call_next(request)


async def get_current_user_optional(request: Request):
    """可选的当前用户获取（不抛出异常）"""
    from app.core.security import decode_token

    try:
        # 尝试从header获取token
        token = request.headers.get("Authorization")
        if not token or not token.startswith("Bearer "):
            return None

        token = token.replace("Bearer ", "")

        return decode_token(token)
    except:
        return None


# 自定义依赖项
async def get_request_id(request: Request) -> str:
    """获取请求ID"""
    return getattr(request.state, "request_id", str(uuid.uuid4()))


async def get_client_ip(request: Request) -> str:
    """获取客户端IP"""
    return (
        request.headers.get("X-Real-IP") or
        request.headers.get("X-Forwarded-For", "").split(",")[0] or
        (request.client.host if request.client else "unknown")
    )
