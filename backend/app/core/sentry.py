"""
Sentry 错误追踪初始化和配置
参考: https://docs.sentry.io/platforms/python/fastapi/
"""

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from typing import Optional


def init_sentry(dsn: Optional[str] = None, environment: str = "production") -> None:
    """
    初始化 Sentry SDK
    
    Args:
        dsn: Sentry DSN 地址，从环境变量 SENTRY_DSN 获取
        environment: 运行环境 ('development', 'staging', 'production')
    """
    if not dsn:
        print("[Sentry] DSN 未配置，跳过 Sentry 初始化")
        return

    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        # 设置采样率，1.0 表示 100%
        traces_sample_rate=0.1,
        # 采样率用于性能监控
        profiles_sample_rate=0.1,
        # 集成
        integrations=[
            FastApiIntegration(
                transaction_style="endpoint",
                # 捕获函数参数，谨慎使用避免敏感信息
                span_request_body=False,
            ),
            StarletteIntegration(transaction_style="endpoint"),
            SqlalchemyIntegration(),
            RedisIntegration(),
        ],
        # 在捕获到异常后是否自动添加用户信息
        send_default_pii=False,
        # 忽略部分常见的框架噪音
        ignore_errors=[
            # FastAPI / Starlette 内部异常
            "starlette.middleware.exceptions",
            "fastapi.middleware.exceptions",
            # 用户主动中断的请求
            "KeyboardInterrupt",
            "SystemExit",
            # 404（可选，按需开启）
            # "HTTPException",
        ],
        # 超过此大小的堆栈跟踪将被截断
        max_breadcrumbs=50,
        # 调试模式（仅开发使用）
        debug=False,
    )
    print(f"[Sentry] 初始化完成，environment={environment}")


def capture_exception(exc: Exception, **kwargs) -> Optional[str]:
    """
    手动上报异常
    
    Returns:
        事件ID，如果未启用则返回 None
    """
    client = sentry_sdk.get_client()
    if client.__class__.__name__ == "NonRecordingClient":
        return None
    event_id = sentry_sdk.capture_exception(exc, **kwargs)
    return event_id


def capture_message(message: str, level: str = "info", **kwargs) -> Optional[str]:
    """
    手动上报消息
    
    Args:
        message: 日志消息
        level: 日志级别 ('debug','info','warning','error','critical')
    """
    client = sentry_sdk.get_client()
    if client.__class__.__name__ == "NonRecordingClient":
        return None
    event_id = sentry_sdk.capture_message(message, level=level, **kwargs)
    return event_id
