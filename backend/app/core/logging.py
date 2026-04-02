"""
改进的日志系统
遵循Python日志最佳实践，提供结构化日志和多种输出方式
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Any, Dict
from contextlib import contextmanager
import json

from app.core.config import settings


class JSONFormatter(logging.Formatter):
    """JSON格式化器 - 用于结构化日志"""

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录为JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # 添加额外字段
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)

        # 添加请求ID（如果有）
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        # 添加用户ID（如果有）
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id

        # 添加客户端IP（如果有）
        if hasattr(record, "client_ip"):
            log_data["client_ip"] = record.client_ip

        return json.dumps(log_data, ensure_ascii=False)


class ColoredFormatter(logging.Formatter):
    """彩色控制台格式化器"""

    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
    }
    RESET = '\033[0m'

    def format(self, record: logging.LogRecord) -> str:
        """格式化带颜色的日志"""
        level_color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{level_color}{record.levelname}{self.RESET}"

        # 格式: [时间] [级别] [模块] 消息
        return "[%(asctime)s] [%(levelname)-8s] [%(name)s] %(message)s"


class RequestLogger(logging.LoggerAdapter):
    """请求日志适配器 - 自动添加请求上下文"""

    def __init__(self, logger: logging.Logger):
        super().__init__(logger, {})

    def process(self, msg: Any, kwargs: Dict[str, Any]) -> tuple:
        """处理日志消息，添加上下文信息"""
        # 从kwargs中提取上下文
        extra = kwargs.get('extra', {})

        # 添加到日志记录
        self.extra = extra

        return msg, kwargs


def setup_logging(
    level: str = "INFO",
    json_output: bool = False,
    log_file: Optional[str] = None,
    log_dir: Optional[str] = None
):
    """
    设置应用日志系统

    Args:
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_output: 是否输出JSON格式日志
        log_file: 日志文件路径
        log_dir: 日志目录（自动创建）
    """
    # 获取根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level))

    # 清除现有处理器
    root_logger.handlers.clear()

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    if json_output:
        console_formatter = JSONFormatter()
    else:
        console_formatter = ColoredFormatter(
            fmt='[%(asctime)s] [%(levelname)-8s] [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # 文件处理器
    if log_file or log_dir:
        # 确定日志目录
        if log_dir:
            log_directory = Path(log_dir)
            log_directory.mkdir(parents=True, exist_ok=True)
            log_file_path = log_directory / f"{datetime.now().strftime('%Y-%m-%d')}.log"
        else:
            log_file_path = Path(log_file)
            log_file_path.parent.mkdir(parents=True, exist_ok=True)

        # 创建文件处理器
        file_handler = logging.FileHandler(log_file_path, encoding='utf-8')
        file_formatter = JSONFormatter()
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)

    # 设置第三方库日志级别
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


# 创建上下文管理器，用于临时日志级别调整
@contextmanager
def temporary_log_level(logger: logging.Logger, level: int):
    """临时更改日志级别"""
    original_level = logger.level
    logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(original_level)


# 预定义的日志记录器
api_logger = logging.getLogger("app.api")
service_logger = logging.getLogger("app.services")
db_logger = logging.getLogger("app.db")
auth_logger = logging.getLogger("app.auth")
security_logger = logging.getLogger("app.security")


def log_api_request(
    method: str,
    path: str,
    status_code: int,
    response_time: float,
    user_id: Optional[int] = None,
    client_ip: Optional[str] = None
):
    """记录API请求"""
    api_logger.info(
        f"{method} {path} - {status_code} - {response_time:.3f}ms",
        extra={
            "request_method": method,
            "request_path": path,
            "status_code": status_code,
            "response_time_ms": round(response_time * 1000, 3),
            "user_id": user_id,
            "client_ip": client_ip
        }
    )


def log_security_event(
    event_type: str,
    details: Dict[str, Any],
    user_id: Optional[int] = None,
    client_ip: Optional[str] = None
):
    """记录安全事件"""
    security_logger.warning(
        f"Security event: {event_type}",
        extra={
            "event_type": event_type,
            "details": details,
            "user_id": user_id,
            "client_ip": client_ip,
            "severity": "high"
        }
    )


def log_error(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    user_id: Optional[int] = None
):
    """记录错误"""
    api_logger.error(
        f"Error occurred: {type(error).__name__}: {str(error)}",
        extra={
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context or {},
            "user_id": user_id
        },
        exc_info=True
    )


def log_performance(
    operation: str,
    duration: float,
    details: Optional[Dict[str, Any]] = None
):
    """记录性能指标"""
    api_logger.info(
        f"Performance: {operation} - {duration:.3f}s",
        extra={
            "operation": operation,
            "duration_seconds": round(duration, 3),
            "details": details or {}
        }
    )


# 在应用启动时调用
if settings.DEBUG:
    setup_logging(level="DEBUG", json_output=False)
else:
    # 生产环境：控制台彩色 + 文件JSON
    setup_logging(
        level="INFO",
        json_output=False,
        log_dir="./logs"
    )
