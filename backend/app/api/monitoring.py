"""
健康检查和监控API
提供服务状态、系统指标、Prometheus metrics等监控信息
"""

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import psutil
import platform
import time
import asyncio
from datetime import datetime, timedelta
from collections import deque
from sqlalchemy import text
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from prometheus_fastapi_instrumentator.metrics import Info
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

from app.core.config import settings
from app.services.redis_service import redis_service
from app.services.meilisearch_service import meilisearch_service
import logging

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])
logger = logging.getLogger(__name__)

# =====================================================
# Prometheus 自定义 Metrics
# =====================================================

# 服务连接状态 Gauges
REDIS_CONNECTION_STATUS = Gauge(
    "app_redis_connection_status",
    "Redis connection status (1=connected, 0=disconnected)"
)
MEILISEARCH_CONNECTION_STATUS = Gauge(
    "app_meilisearch_connection_status",
    "Meilisearch connection status (1=connected, 0=disconnected)"
)
DATABASE_CONNECTION_STATUS = Gauge(
    "app_database_connection_status",
    "Database connection status (1=connected, 0=disconnected)"
)

# 数据库慢查询计数
SLOW_QUERY_COUNT = Counter(
    "app_slow_query_total",
    "Total number of slow database queries",
    ["operation"]
)

# 系统资源 Gauges
SYSTEM_CPU_PERCENT = Gauge(
    "app_system_cpu_percent",
    "System CPU usage percentage"
)
SYSTEM_MEMORY_PERCENT = Gauge(
    "app_system_memory_percent",
    "System memory usage percentage"
)
SYSTEM_DISK_PERCENT = Gauge(
    "app_system_disk_percent",
    "System disk usage percentage"
)

# Meilisearch 响应时间
MEILISEARCH_SEARCH_DURATION = Histogram(
    "app_meilisearch_search_duration_seconds",
    "Meilisearch search duration in seconds",
    buckets=[0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5]
)

# =====================================================
# 请求耗时滑动窗口（用于 P50/P95/P99 计算）
# =====================================================
class LatencyTracker:
    """滑动窗口延迟跟踪器"""

    def __init__(self, window_seconds: int = 300, max_samples: int = 10000):
        self.window_seconds = window_seconds
        self.max_samples = max_samples
        self._samples: deque = deque(maxlen=max_samples)

    def add(self, latency_ms: float):
        """记录一个延迟样本"""
        self._samples.append((time.time(), latency_ms))

    def _clean_old(self):
        """清除超出窗口的样本"""
        cutoff = time.time() - self.window_seconds
        while self._samples and self._samples[0][0] < cutoff:
            self._samples.popleft()

    def percentiles(self) -> Dict[str, float]:
        """计算 P50/P95/P99"""
        self._clean_old()
        if not self._samples:
            return {"p50": 0.0, "p95": 0.0, "p99": 0.0}

        values = sorted(s[1] for s in self._samples)
        n = len(values)
        return {
            "p50": values[int(n * 0.50) - 1] if n >= 1 else 0.0,
            "p95": values[max(0, int(n * 0.95) - 1)] if n >= 1 else 0.0,
            "p99": values[max(0, int(n * 0.99) - 1)] if n >= 1 else 0.0,
        }


# 全局延迟跟踪器
request_latency_tracker = LatencyTracker(window_seconds=300, max_samples=10000)

# =====================================================
# Prometheus Instrumentator 初始化
# =====================================================
instrumentator = Instrumentator(
    should_group_status_codes=False,
    should_ignore_untemplated=True,
    should_instrument_requests_inprogress=True,
    excluded_handlers=["/metrics", "/health", "/ready", "/live"],
    inprogress_name="app_http_requests_inprogress",
    inprogress_labels=True,
)

# 添加默认指标（请求耗时直方图、请求计数等）
instrumentator.add(
    metrics.default(
        metric_namespace="app",
        metric_subsystem="http",
        # 覆盖默认的请求时长 histogram buckets，聚焦于 Web 服务典型延迟区间
        latency_highr_buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 10.0),
    )
)


def setup_prometheus_metrics(app):
    """配置 Prometheus 指标收集器（注册到 FastAPI app）"""
    instrumentator.instrument(app).expose(
        app,
        endpoint="/metrics",
        include_in_schema=True,
        tags=["Monitoring"],
    )
    logger.info("Prometheus metrics instrumentation enabled at /metrics")


# =====================================================
# 异步定期更新系统指标（后台任务）
# =====================================================
async def _update_system_metrics_loop():
    """定期更新系统指标到 Prometheus Gauges"""
    while True:
        try:
            # CPU
            cpu = psutil.cpu_percent(interval=None)
            SYSTEM_CPU_PERCENT.set(cpu)

            # Memory
            mem = psutil.virtual_memory()
            SYSTEM_MEMORY_PERCENT.set(mem.percent)

            # Disk
            disk = psutil.disk_usage('/')
            SYSTEM_DISK_PERCENT.set(disk.percent)

            # Redis
            try:
                if redis_service.is_available() and redis_service.client:
                    await redis_service.client.ping()
                    REDIS_CONNECTION_STATUS.set(1)
                else:
                    REDIS_CONNECTION_STATUS.set(0)
            except Exception:
                REDIS_CONNECTION_STATUS.set(0)

            # Meilisearch
            try:
                if meilisearch_service.is_available():
                    MEILISEARCH_CONNECTION_STATUS.set(1)
                else:
                    MEILISEARCH_CONNECTION_STATUS.set(0)
            except Exception:
                MEILISEARCH_CONNECTION_STATUS.set(0)

            # Database
            try:
                from app.db.database import async_session_maker
                async with async_session_maker() as db:
                    await db.execute(text("SELECT 1"))
                DATABASE_CONNECTION_STATUS.set(1)
            except Exception:
                DATABASE_CONNECTION_STATUS.set(0)

        except Exception as e:
            logger.error(f"Error updating system metrics: {e}")

        await asyncio.sleep(15)  # 每15秒更新一次


# =====================================================
# 数据库慢查询追踪
# =====================================================
class SlowQueryTracker:
    """慢查询日志记录器"""

    def __init__(self, threshold_ms: float = 1000.0, max_log_size: int = 100):
        self.threshold_ms = threshold_ms
        self._log: deque = deque(maxlen=max_log_size)
        self._lock = asyncio.Lock()

    async def record(self, operation: str, duration_ms: float, query: str = ""):
        """记录一次查询"""
        if duration_ms >= self.threshold_ms:
            async with self._lock:
                self._log.append({
                    "timestamp": datetime.utcnow().isoformat(),
                    "operation": operation,
                    "duration_ms": round(duration_ms, 2),
                    "query": query[:200] if query else "",
                })
            SLOW_QUERY_COUNT.labels(operation=operation).inc()
            logger.warning(
                f"Slow query detected [{operation}]: {duration_ms:.2f}ms"
                + (f" | {query[:100]}" if query else "")
            )

    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取最近的慢查询日志"""
        return list(self._log)[-limit:]


slow_query_tracker = SlowQueryTracker(threshold_ms=1000.0)


async def tracked_db_query(operation: str, query: str, coro):
    """包装数据库查询，自动跟踪慢查询"""
    start = time.perf_counter()
    try:
        result = await coro
        duration_ms = (time.perf_counter() - start) * 1000
        await slow_query_tracker.record(operation, duration_ms, query)
        return result
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000
        await slow_query_tracker.record(operation, duration_ms, query)
        raise


# =====================================================
# Request latency middleware hook（记录到滑动窗口）
# =====================================================
def setup_request_latency_hook():
    """注册 Prometheus instrumentator 的请求完成钩子"""

    def latency_hook(info: Info, **kwargs):
        # info.response_time 是秒，转为毫秒
        latency_ms = (info.modified_duration or info.duration) * 1000
        request_latency_tracker.add(latency_ms)

    instrumentator.add(latency_hook)


setup_request_latency_hook()


# =====================================================
# Pydantic Models
# =====================================================
class HealthCheckResponse(BaseModel):
    """健康检查响应（含系统指标）"""
    status: str
    timestamp: str
    services: Dict[str, Dict[str, Any]]
    system: Optional[Dict[str, Any]] = None


class SystemMetricsResponse(BaseModel):
    """系统指标响应"""
    system: Dict[str, Any]
    services: Dict[str, Any]
    database: Dict[str, Any]
    cache: Dict[str, Any]
    latency: Dict[str, float]


class SlowQueryResponse(BaseModel):
    """慢查询日志响应"""
    threshold_ms: float
    count: int
    queries: List[Dict[str, Any]]


# =====================================================
# API Endpoints
# =====================================================
@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    全面的健康检查（含系统指标）

    检查所有服务的健康状态以及 CPU/内存/磁盘
    """
    services_status = {}
    overall_status = "healthy"

    # 1. 数据库检查
    try:
        from app.db.database import async_session_maker
        async with async_session_maker() as db:
            result = await db.execute(text("SELECT 1"))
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
            try:
                await redis_service.client.ping()
                services_status["redis"] = {
                    "status": "healthy",
                    "message": "Redis connection successful"
                }
            except Exception as ping_err:
                services_status["redis"] = {
                    "status": "unhealthy",
                    "message": f"Ping failed: {ping_err}"
                }
                overall_status = "degraded"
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
    except Exception as e:
        services_status["openai"] = {
            "status": "error",
            "message": str(e)
        }

    # 5. 系统指标（健康检查中直接获取）
    try:
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        system_health = {
            "cpu_percent": round(cpu_percent, 1),
            "memory_percent": round(memory.percent, 1),
            "memory_available_gb": round(memory.available / (1024**3), 2),
            "disk_percent": round(disk.percent, 1),
            "disk_free_gb": round(disk.free / (1024**3), 2),
        }

        # 如果系统资源过高，标记为 degraded
        if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
            overall_status = "degraded"
            system_health["warning"] = "High resource usage detected"
    except Exception as e:
        system_health = {"error": str(e)}

    return HealthCheckResponse(
        status=overall_status,
        timestamp=datetime.utcnow().isoformat(),
        services=services_status,
        system=system_health,
    )


@router.get("/readiness")
async def readiness_probe():
    """就绪探针（Kubernetes就绪检查）"""
    try:
        from app.db.database import async_session_maker
        async with async_session_maker() as db:
            await db.execute(text("SELECT 1"))
        db_ready = True
    except:
        db_ready = False

    if not db_ready:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not ready"
        )

    return {"status": "ready"}


@router.get("/liveness")
async def liveness_probe():
    """存活探针（Kubernetes存活检查）"""
    return {"status": "alive"}


@router.get("/metrics", include_in_schema=False)
async def prometheus_metrics():
    """
    Prometheus metrics 端点

    输出 Prometheus 格式的指标数据
    """
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


@router.get("/metrics/json", tags=["Monitoring"])
async def metrics_json():
    """
    JSON 格式的指标数据（含 P50/P95/P99 延迟）

    便于自行消费指标而无需解析 Prometheus 格式
    """
    # 刷新延迟百分位数
    latency_percentiles = request_latency_tracker.percentiles()

    # 系统指标
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/')

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "latency": latency_percentiles,
        "system": {
            "cpu_percent": round(cpu, 1),
            "memory_percent": round(mem.percent, 1),
            "memory_available_gb": round(mem.available / (1024**3), 2),
            "disk_percent": round(disk.percent, 1),
            "disk_free_gb": round(disk.free / (1024**3), 2),
        },
        "services": {
            "redis": {
                "available": redis_service.is_available(),
                "connection_status": 1 if (redis_service.is_available()) else 0,
            },
            "meilisearch": {
                "available": meilisearch_service.is_available(),
                "connection_status": 1 if (meilisearch_service.is_available()) else 0,
            },
        },
        "database": {
            "connection_status": 1,  # 如果能响应即为健康
        },
        "slow_queries": {
            "recent_count": len(slow_query_tracker.get_recent()),
            "threshold_ms": slow_query_tracker.threshold_ms,
        }
    }


@router.get("/metrics/slow-queries", response_model=SlowQueryResponse, tags=["Monitoring"])
async def get_slow_queries(limit: int = 20):
    """
    获取最近的慢查询日志

    - threshold: 慢查询阈值（ms），默认 1000
    - limit: 返回条数，默认 20
    """
    queries = slow_query_tracker.get_recent(limit=limit)
    return SlowQueryResponse(
        threshold_ms=slow_query_tracker.threshold_ms,
        count=len(queries),
        queries=queries
    )


@router.get("/metrics/latency", tags=["Monitoring"])
async def get_latency_percentiles():
    """
    获取请求延迟百分位数

    基于最近 5 分钟的滑动窗口计算
    """
    percentiles = request_latency_tracker.percentiles()
    return {
        "window_seconds": request_latency_tracker.window_seconds,
        "sample_count": len(request_latency_tracker._samples),
        "p50_ms": round(percentiles["p50"], 3),
        "p95_ms": round(percentiles["p95"], 3),
        "p99_ms": round(percentiles["p99"], 3),
    }


@router.get("/metrics/system", tags=["Monitoring"])
async def get_system_metrics():
    """
    获取详细系统指标

    CPU/内存/磁盘/网络等详细信息
    """
    cpu = psutil.cpu_percent(interval=1, percpu=True)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    net = psutil.net_io_counters()

    try:
        load_avg = psutil.getloadavg()
    except AttributeError:
        load_avg = [0.0, 0.0, 0.0]  # Windows 不支持

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "cpu": {
            "percent_total": round(sum(cpu) / len(cpu), 1),
            "percent_per_core": [round(p, 1) for p in cpu],
            "count": len(cpu),
            "load_average": [round(x, 2) for x in load_avg],
        },
        "memory": {
            "total_gb": round(mem.total / (1024**3), 2),
            "available_gb": round(mem.available / (1024**3), 2),
            "used_gb": round(mem.used / (1024**3), 2),
            "percent": round(mem.percent, 1),
        },
        "disk": {
            "total_gb": round(disk.total / (1024**3), 2),
            "used_gb": round(disk.used / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "percent": round(disk.percent, 1),
        },
        "network": {
            "bytes_sent_mb": round(net.bytes_sent / (1024**2), 2),
            "bytes_recv_mb": round(net.bytes_recv / (1024**2), 2),
            "packets_sent": net.packets_sent,
            "packets_recv": net.packets_recv,
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "hostname": platform.node(),
            "python_version": platform.python_version(),
        }
    }


@router.get("/config")
async def get_public_config():
    """获取公开配置信息（不包含敏感信息）"""
    return {
        "app_name": settings.APP_NAME,
        "version": "1.0.0",
        "debug": settings.DEBUG,
        "features": {
            "redis_enabled": redis_service.is_available(),
            "meilisearch_enabled": meilisearch_service.is_available(),
            "openai_enabled": bool(settings.OPENAI_API_KEY),
            "rate_limiting": True,
            "prometheus_metrics": True,
        }
    }


@router.get("/rate-limits")
async def get_rate_limits():
    """获取速率限制配置"""
    from app.core.rate_limit import get_rate_limit_config

    config = get_rate_limit_config()

    return {
        "config": config,
        "explanation": {
            "default_limit": "100 requests per 60 seconds",
            "api_limits": "Specific endpoints have custom limits",
            "headers": "Rate limit information is returned in response headers",
            "retry_after": "When rate limited, check Retry-After header"
        }
    }
