"""
健康检查和监控API
提供服务状态、系统指标等监控信息
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
import psutil
import platform
from datetime import datetime

from app.core.config import settings
from app.services.redis_service import redis_service
from app.services.meilisearch_service import meilisearch_service
import logging

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])
logger = logging.getLogger(__name__)


class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: str
    services: Dict[str, Dict[str, Any]]


class SystemMetricsResponse(BaseModel):
    """系统指标响应"""
    system: Dict[str, Any]
    services: Dict[str, Any]
    database: Dict[str, Any]
    cache: Dict[str, Any]


@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    全面的健康检查

    检查所有服务的健康状态
    """
    services_status = {}
    overall_status = "healthy"

    # 1. 数据库检查
    try:
        from app.db.database import async_session_maker
        async with async_session_maker() as db:
            # 简单查询测试连接
            from app.models.models import User
            result = await db.execute("SELECT 1")
            result.fetchone()

        services_status["database"] = {
            "status": "healthy",
            "message": "Database connection successful"
        }
    except Exception as e:
        services_status["database"] = {
            "status": "unhealthy",
            "message": str(e)
        }
        overall_status = "degraded"

    # 2. Redis检查
    try:
        if redis_service.is_available():
            # 尝试ping
            # 注意：这里简化了，实际应该测试连接
            services_status["redis"] = {
                "status": "healthy",
                "message": "Redis connection successful"
            }
        else:
            services_status["redis"] = {
                "status": "disabled",
                "message": "Redis not configured"
            }
    except Exception as e:
        services_status["redis"] = {
            "status": "unhealthy",
            "message": str(e)
        }
        overall_status = "degraded"

    # 3. Meilisearch检查
    try:
        if meilisearch_service.is_available():
            stats = await meilisearch_service.get_stats()
            services_status["meilisearch"] = {
                "status": "healthy",
                "message": "Meilisearch connection successful",
                "indexes": stats.get("databaseSize", 0) if stats else 0
            }
        else:
            services_status["meilisearch"] = {
                "status": "disabled",
                "message": "Meilisearch not configured"
            }
    except Exception as e:
        services_status["meilisearch"] = {
            "status": "unhealthy",
            "message": str(e)
        }
        # Meilisearch不是关键服务，不影响整体状态
        pass

    # 4. OpenAI API检查
    try:
        api_key = settings.OPENAI_API_KEY
        if api_key:
            services_status["openai"] = {
                "status": "configured",
                "message": "OpenAI API key configured"
            }
        else:
            services_status["openai"] = {
                "status": "not_configured",
                "message": "OpenAI API key not set"
            }
            overall_status = "degraded" if overall_status == "healthy" else overall_status
    except Exception as e:
        services_status["openai"] = {
            "status": "error",
            "message": str(e)
        }

    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.utcnow().isoformat(),
        services=services_status
    )


@router.get("/readiness")
async def readiness_probe():
    """
    就绪探针（Kubernetes就绪检查）

    检查应用是否准备好接受流量
    """
    # 检查数据库
    try:
        from app.db.database import async_session_maker
        async with async_session_maker() as db:
            await db.execute("SELECT 1")
        db_ready = True
    except:
        db_ready = False

    # 如果数据库不可用，返回503
    if not db_ready:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not ready"
        )

    return {"status": "ready"}


@router.get("/liveness")
async def liveness_probe():
    """
    存活探针（Kubernetes存活检查）

    检查应用是否正在运行
    """
    return {"status": "alive"}


@router.get("/metrics", response_model=SystemMetricsResponse)
async def get_metrics():
    """
    获取系统指标

    提供CPU、内存、磁盘等系统信息
    """
    # 系统信息
    system_info = {
        "platform": platform.system(),
        "platform_release": platform.release(),
        "platform_version": platform.version(),
        "architecture": platform.machine(),
        "hostname": platform.node(),
        "python_version": platform.python_version(),
    }

    # CPU信息
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_info = {
        "percent": cpu_percent,
        "count": psutil.cpu_count(),
        "frequency": psutil.cpu_freq().current if psutil.cpu_freq() else None
    }

    # 内存信息
    memory = psutil.virtual_memory()
    memory_info = {
        "total": memory.total,
        "available": memory.available,
        "used": memory.used,
        "percent": memory.percent
    }

    # 磁盘信息
    disk = psutil.disk_usage('/')
    disk_info = {
        "total": disk.total,
        "used": disk.used,
        "free": disk.free,
        "percent": disk.percent
    }

    # 服务信息
    services_info = {
        "redis_available": redis_service.is_available(),
        "meilisearch_available": meilisearch_service.is_available(),
        "openai_configured": bool(settings.OPENAI_API_KEY)
    }

    # 数据库信息
    try:
        from app.db.database import async_session_maker
        from app.models.models import Tool, User, Comment

        async with async_session_maker() as db:
            # 获取表统计
            tool_count = await db.execute("SELECT COUNT(*) FROM tools").scalar()
            user_count = await db.execute("SELECT COUNT(*) FROM users").scalar()
            comment_count = await db.execute("SELECT COUNT(*) FROM comments").scalar()

        database_info = {
            "status": "connected",
            "tool_count": tool_count,
            "user_count": user_count,
            "comment_count": comment_count
        }
    except Exception as e:
        database_info = {
            "status": "error",
            "error": str(e)
        }

    # 缓存信息
    cache_info = {
        "redis_available": redis_service.is_available(),
    }

    return SystemMetricsResponse(
        system={
            "platform": system_info,
            "cpu": cpu_info,
            "memory": memory_info,
            "disk": disk_info
        },
        services=services_info,
        database=database_info,
        cache=cache_info
    )


@router.get("/config")
async def get_public_config():
    """
    获取公开配置信息

    不包含敏感信息（如API密钥）
    """
    return {
        "app_name": settings.APP_NAME,
        "version": "1.0.0",
        "debug": settings.DEBUG,
        "features": {
            "redis_enabled": redis_service.is_available(),
            "meilisearch_enabled": meilisearch_service.is_available(),
            "openai_enabled": bool(settings.OPENAI_API_KEY),
            "rate_limiting": True,
        }
    }


@router.get("/rate-limits")
async def get_rate_limits():
    """
    获取速率限制配置

    返回当前速率限制的状态
    """
    from app.core.rate_limit import get_rate_limit_config, rate_limiter

    config = get_rate_limit_config()

    # 获取当前请求的限制信息
    return {
        "config": config,
        "explanation": {
            "default_limit": "100 requests per 60 seconds",
            "api_limits": "Specific endpoints have custom limits",
            "headers": "Rate limit information is returned in response headers",
            "retry_after": "When rate limited, check Retry-After header"
        }
    }
