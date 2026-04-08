"""
速率限制中间件
实现API速率限制，防止滥用和DDoS攻击
"""

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Callable, Dict
from collections import defaultdict
from datetime import datetime, timedelta
import asyncio

from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """速率限制器类"""

    def __init__(self):
        """初始化速率限制器"""
        # 存储客户端请求记录: {ip: [(timestamp, count)]}
        self.requests: Dict[str, list] = defaultdict(list)
        # 存储客户端封禁记录: {ip: (ban_until, reason)}
        self.bans: Dict[str, tuple] = {}

    async def is_allowed(
        self,
        client_id: str,
        max_requests: int,
        window_seconds: int
    ) -> tuple[bool, int]:
        """
        检查请求是否被允许

        Args:
            client_id: 客户端标识（IP地址）
            max_requests: 时间窗口内允许的最大请求数
            window_seconds: 时间窗口（秒）

        Returns:
            (是否允许, 剩余请求数)
        """
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=window_seconds)

        # 检查是否被封禁
        if client_id in self.bans:
            ban_until, reason = self.bans[client_id]
            if now < ban_until:
                remaining_seconds = (ban_until - now).total_seconds()
                return False, -remaining_seconds
            else:
                # 封禁过期，移除
                del self.bans[client_id]

        # 清理过期记录
        self.requests[client_id] = [
            (ts, count) for ts, count in self.requests[client_id]
            if ts > window_start
        ]

        # 计算当前窗口内的请求数
        current_count = sum(count for _, count in self.requests[client_id])

        if current_count >= max_requests:
            # 暂时封禁（基于严重程度）
            if current_count > max_requests * 2:
                # 严重超限，封禁1小时
                ban_time = now + timedelta(hours=1)
                self.bans[client_id] = (ban_time, "severe_rate_limit")
                logger.warning(f"Client {client_id} banned for 1 hour due to severe rate limit")
            return False, 0

        # 记录此次请求
        self.requests[client_id].append((now, 1))
        remaining = max_requests - current_count
        return True, remaining

    async def ban_client(
        self,
        client_id: str,
        duration_minutes: int = 60,
        reason: str = "manual_ban"
    ):
        """
        封禁客户端

        Args:
            client_id: 客户端标识
            duration_minutes: 封禁时长（分钟）
            reason: 封禁原因
        """
        ban_until = datetime.utcnow() + timedelta(minutes=duration_minutes)
        self.bans[client_id] = (ban_until, reason)
        logger.warning(f"Client {client_id} banned for {duration_minutes} minutes. Reason: {reason}")

    def clear_client(self, client_id: str):
        """清除客户端记录（解封）"""
        if client_id in self.requests:
            del self.requests[client_id]
        if client_id in self.bans:
            del self.bans[client_id]


# 全局限速器实例
rate_limiter = RateLimiter()


async def rate_limit_middleware(
    request: Request,
    call_next: Callable,
    default_limit: int = 100,
    default_window: int = 60,
    api_limits: Dict[str, Dict[str, int]] = None
):
    """
    速率限制中间件

    Args:
        request: FastAPI请求对象
        call_next: 下一个中间件/路由
        default_limit: 默认请求数限制
        default_window: 默认时间窗口（秒）
        api_limits: 特定API的速率限制
                  格式: {"/api/path": {"limit": 10, "window": 60}}
    """
    # 获取客户端标识（优先使用真实IP）
    client_id = request.headers.get("X-Real-IP") or \
               request.headers.get("X-Forwarded-For", "").split(",")[0] or \
               request.client.host if request.client else "unknown"

    # 确定当前路径的限制
    path = request.url.path
    limit_config = {}

    # 检查特定API的限制
    if api_limits:
        for api_path, config in api_limits.items():
            if path.startswith(api_path):
                limit_config = config
                break

    # 使用特定限制或默认限制
    max_requests = limit_config.get("limit", default_limit)
    window_seconds = limit_config.get("window", default_window)

    # 跳过健康检查等内部端点
    if path in ["/health", "/api/health", "/", "/metrics"]:
        response = await call_next(request)
        return response

    # 跳过已认证的管理员
    if hasattr(request.state, "user"):
        user = request.state.user
        role = user.role if hasattr(user, "role") else (user.get("role") if isinstance(user, dict) else None)
        if role == "admin":
            response = await call_next(request)
            return response

    # 检查速率限制
    allowed, remaining = await rate_limiter.is_allowed(
        client_id,
        max_requests,
        window_seconds
    )

    # 添加速率限制头
    headers = {
        "X-RateLimit-Limit": str(max_requests),
        "X-RateLimit-Remaining": str(max(0, remaining)),
        "X-RateLimit-Window": str(window_seconds),
    }

    if not allowed:
        if remaining < 0:
            # 被封禁
            wait_time = int(abs(remaining))
            logger.warning(f"Client {client_id} is banned. Wait time: {wait_time}s")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "too_many_requests",
                    "message": f"Client banned for {wait_time} seconds",
                    "retry_after": wait_time
                },
                headers={
                    **headers,
                    "Retry-After": str(wait_time),
                }
            )
        else:
            # 超出限制
            logger.warning(f"Client {client_id} exceeded rate limit")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "too_many_requests",
                    "message": "Rate limit exceeded",
                    "retry_after": window_seconds
                },
                headers={
                    **headers,
                    "Retry-After": str(window_seconds),
                }
            )

    # 继续处理请求
    response = await call_next(request)
    response.headers.update(headers)
    return response


# API速率限制配置
API_RATE_LIMITS = {
    # 认证相关
    "/api/auth/login": {"limit": 10, "window": 60},
    "/api/auth/register": {"limit": 5, "window": 3600},

    # AI相关（限制API调用）
    "/api/rag": {"limit": 20, "window": 60},
    "/api/rag/chat": {"limit": 10, "window": 60},
    "/api/rag/chat/stream": {"limit": 5, "window": 60},

    # 搜索相关
    "/api/tools/search": {"limit": 30, "window": 60},

    # 爬虫同步（严格限制）
    "/api/crawler": {"limit": 5, "window": 60},
    "/api/github": {"limit": 10, "window": 60},

    # 管理接口（更严格）
    "/api/admin": {"limit": 50, "window": 60},
}


def get_rate_limit_config():
    """获取速率限制配置"""
    return {
        "default": {"limit": 100, "window": 60},
        "api_specific": API_RATE_LIMITS,
        "banned_clients_count": len(rate_limiter.bans),
        "active_requests_count": sum(len(reqs) for reqs in rate_limiter.requests.values())
    }
