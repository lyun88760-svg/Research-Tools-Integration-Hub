"""Application logging utilities."""

import json
import logging
import sys
import contextvars
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

request_id_ctx_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("request_id", default=None)

from app.core.config import settings

class RequestContextFilter(logging.Filter):
    """Filter that injects request context like request_id."""
    def filter(self, record: logging.LogRecord) -> bool:
        req_id = request_id_ctx_var.get()
        if req_id:
            record.request_id = req_id
        return True



class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logs."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        if hasattr(record, "client_ip"):
            log_data["client_ip"] = record.client_ip

        return json.dumps(log_data, ensure_ascii=False)


class ColoredFormatter(logging.Formatter):
    """Console formatter with ANSI colors."""

    COLORS = {
        "DEBUG": "\033[36m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[35m",
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        original_levelname = record.levelname
        try:
            level_color = self.COLORS.get(record.levelname, self.RESET)
            if level_color != self.RESET:
                record.levelname = f"{level_color}{record.levelname}{self.RESET}"
            return super().format(record)
        finally:
            record.levelname = original_levelname


class RequestLogger(logging.LoggerAdapter):
    """Logger adapter that injects request context."""

    def __init__(self, logger: logging.Logger):
        super().__init__(logger, {})

    def process(self, msg: Any, kwargs: Dict[str, Any]) -> tuple:
        extra = kwargs.get("extra", {})
        self.extra = extra
        return msg, kwargs


def setup_logging(
    level: str = "INFO",
    json_output: bool = False,
    log_file: Optional[str] = None,
    log_dir: Optional[str] = None,
):
    """Configure logging handlers and formatters."""
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level))
    root_logger.handlers.clear()

    console_handler = logging.StreamHandler(sys.stdout)
    if json_output:
        console_formatter = JSONFormatter()
    else:
        console_formatter = ColoredFormatter(
            fmt="[%(asctime)s] [%(levelname)-8s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    console_handler.setFormatter(console_formatter)
    console_handler.addFilter(RequestContextFilter())
    root_logger.addHandler(console_handler)

    if log_file or log_dir:
        if log_dir:
            log_directory = Path(log_dir)
            log_directory.mkdir(parents=True, exist_ok=True)
            log_file_path = log_directory / f"{datetime.now().strftime('%Y-%m-%d')}.log"
        else:
            log_file_path = Path(log_file)
            log_file_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_file_path, encoding="utf-8")
        file_handler.setFormatter(JSONFormatter())
        file_handler.addFilter(RequestContextFilter())
        root_logger.addHandler(file_handler)

    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


@contextmanager
def temporary_log_level(logger: logging.Logger, level: int):
    """Temporarily set a logger level."""
    original_level = logger.level
    logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(original_level)


api_logger = logging.getLogger("app.api")
service_logger = logging.getLogger("app.services")
db_logger = logging.getLogger("app.db")
auth_logger = logging.getLogger("app.auth")
security_logger = logging.getLogger("app.security")


def log_debug(message: str, details: Optional[Dict[str, Any]] = None):
    """Log detailed debug information."""
    if settings.DEBUG:
        api_logger.debug(
            message,
            extra={"details": details or {}}
        )


def log_api_request(
    method: str,
    path: str,
    status_code: int,
    response_time: float,
    user_id: Optional[int] = None,
    client_ip: Optional[str] = None,
):
    """Log API request metrics."""
    api_logger.info(
        f"{method} {path} - {status_code} - {response_time:.3f}ms",
        extra={
            "request_method": method,
            "request_path": path,
            "status_code": status_code,
            "response_time_ms": round(response_time * 1000, 3),
            "user_id": user_id,
            "client_ip": client_ip,
        },
    )


def log_security_event(
    event_type: str,
    details: Dict[str, Any],
    user_id: Optional[int] = None,
    client_ip: Optional[str] = None,
):
    """Log security events."""
    security_logger.warning(
        f"Security event: {event_type}",
        extra={
            "event_type": event_type,
            "details": details,
            "user_id": user_id,
            "client_ip": client_ip,
            "severity": "high",
        },
    )


def log_error(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    user_id: Optional[int] = None,
):
    """Log errors with context."""
    api_logger.error(
        f"Error occurred: {type(error).__name__}: {str(error)}",
        extra={
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context or {},
            "user_id": user_id,
        },
        exc_info=True,
    )


def log_performance(
    operation: str,
    duration: float,
    details: Optional[Dict[str, Any]] = None,
):
    """Log performance metrics."""
    api_logger.info(
        f"Performance: {operation} - {duration:.3f}s",
        extra={
            "operation": operation,
            "duration_seconds": round(duration, 3),
            "details": details or {},
        },
    )


if settings.DEBUG:
    setup_logging(level="DEBUG", json_output=False)
else:
    setup_logging(level="INFO", json_output=False, log_dir="./logs")
