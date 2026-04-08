"""
科研助手-工具集成平台 - FastAPI 后端主入口
SQLite + sqlite-vec + Redis + Meilisearch 版本
"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings as app_settings
from app.db.database import DATABASE_URL, init_db, async_session_maker
from app.services.github_sync_service import scheduler_manager
from app.services.redis_service import redis_service
from app.services.meilisearch_service import meilisearch_service
from app.core.logging import setup_logging
from app.core.exceptions import setup_error_handlers
from app.core.middleware import add_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时
    print(f"Starting {app_settings.APP_NAME}...")

    # 初始化 Sentry（必须在其他初始化之前，以便捕获所有启动错误）
    from app.core.sentry import init_sentry
    init_sentry(
        dsn=app_settings.SENTRY_DSN,
        environment=app_settings.SENTRY_ENVIRONMENT,
    )

    # 初始化日志
    setup_logging(
        level="DEBUG" if app_settings.DEBUG else "INFO",
        json_output=False,
        log_dir="./logs"
    )

    # 初始化数据库
    await init_db()

    # 初始化 Redis
    try:
        await redis_service.initialize()
    except Exception as e:
        print(f"[WARN] Redis initialization failed: {e}")

    # 初始化 Meilisearch
    try:
        await meilisearch_service.initialize()
    except Exception as e:
        print(f"[WARN] Meilisearch initialization failed: {e}")

    # 启动 GitHub 同步调度器
    try:
        await scheduler_manager.start()
    except Exception as e:
        print(f"[WARN] Scheduler start failed: {e}")

    # 启动 Prometheus metrics 后台更新任务
    from app.api.monitoring import _update_system_metrics_loop
    metrics_task = asyncio.create_task(_update_system_metrics_loop())

    yield

    # 关闭时
    print("Shutting down...")

    # 取消 metrics 后台任务
    metrics_task.cancel()
    try:
        await metrics_task
    except asyncio.CancelledError:
        pass

    try:
        await scheduler_manager.stop()
    except Exception as e:
        print(f"[WARN] Scheduler stop failed: {e}")

    # 关闭 Redis
    try:
        await redis_service.close()
    except Exception as e:
        print(f"[WARN] Redis close failed: {e}")


app = FastAPI(
    title=app_settings.APP_NAME,
    description="科研工具导航与分发平台 API (SQLite + sqlite-vec + Redis + Meilisearch)",
    version="1.0.0",
    debug=app_settings.DEBUG,
    lifespan=lifespan
)

# 设置错误处理器
setup_error_handlers(app)

# 设置中间件
add_middleware(app)

# 设置 Prometheus metrics（必须在 include_routers 之前）
from app.api.monitoring import setup_prometheus_metrics
setup_prometheus_metrics(app)


# =====================================================
# 注册路由
# =====================================================
def include_routers():
    """注册所有路由"""
    from app.api import auth, tools, rag, crawler, github, tools_admin, translations, comments, comments_admin, settings, ranking, monitoring, favorites, history, tool_submissions, users_admin, literature

    app.include_router(auth.router)
    app.include_router(tools.router)
    app.include_router(rag.router)
    app.include_router(crawler.router)
    app.include_router(github.router)
    app.include_router(tools_admin.router)
    app.include_router(translations.router)
    app.include_router(comments.router)
    app.include_router(comments_admin.router)
    app.include_router(settings.router)
    app.include_router(ranking.router)
    app.include_router(ranking.router_aliases)
    app.include_router(monitoring.router)
    app.include_router(favorites.router)
    app.include_router(history.router)
    app.include_router(tool_submissions.router)
    app.include_router(users_admin.router)
    app.include_router(literature.router)


include_routers()


@app.get("/")
async def root():
    return {
        "name": app_settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "database": "sqlite" if DATABASE_URL.lower().startswith("sqlite") else "postgresql"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# =====================================================
# 数据库初始化命令
# =====================================================
@app.post("/init-db")
async def initialize_database():
    """初始化数据库 (手动触发)"""
    await init_db()
    return {"message": "Database initialized"}


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
