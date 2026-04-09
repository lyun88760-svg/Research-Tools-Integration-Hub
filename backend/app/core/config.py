"""
应用配置模块

从环境变量加载所有配置项，支持 .env 文件。
生产环境必须设置：SECRET_KEY、DATABASE_URL 等关键变量。

环境变量优先级高于 .env 文件中的值。
"""

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """应用配置类，所有配置项从环境变量读取。"""

    # ===== 应用基础 =====
    APP_NAME: str = "科研助手-工具集成平台"
    DEBUG: bool = True

    # ===== 数据库配置 =====
    # 默认使用 SQLite（相对路径，相对于 backend/ 目录）
    # 生产环境：覆盖 DATABASE_URL 使用 PostgreSQL
    DATABASE_URL: str = ""
    SQLite_DB_PATH: str = str(Path(__file__).parent.parent.parent / "data" / "research_tools.db")

    # ===== Redis（可选，用于缓存和热门榜单统计） =====
    # 格式: redis://host:port/db
    REDIS_URL: str = "redis://localhost:6379/0"

    # ===== Meilisearch（可选，用于全文搜索） =====
    MEILISEARCH_URL: str = "http://localhost:7700"
    MEILISEARCH_KEY: str = ""

    # ===== 安全配置 =====
    # 生产环境：使用 openssl rand -hex 32 生成强密钥
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"  # JWT 签名算法
    # Token 过期时间，默认 7 天
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    # ===== GitHub API =====
    # 可选：用于绕过 GitHub API 速率限制（60 req/hour → 5000 req/hour）
    GITHUB_TOKEN: Optional[str] = None

    # ===== OpenAI / 兼容 API（RAG 语义搜索和 AI 对话） =====
    # OPENAI_API_KEY: OpenAI API 密钥
    # OPENAI_API_BASE: 可覆盖为兼容 API 地址（如 Zhipu AI、DeepSeek 等）
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_BASE: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4"  # 对话模型
    EMBEDDING_MODEL: str = "text-embedding-ada-002"  # 向量化模型

    # ===== Sentry 错误追踪 =====
    # DSN 获取地址: https://sentry.io/settings/your-org/project/backend/keys/
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug_flag(cls, value: Any) -> Any:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "prod", "production", "off", "0", "false", "no"}:
                return False
            if normalized in {"dev", "development", "on", "1", "true", "yes"}:
                return True
        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if not self.DEBUG:
            if self.SECRET_KEY == "your-secret-key-change-in-production":
                raise ValueError("In production mode, SECRET_KEY must be a strong, unique value instead of the default.")
            if not self.DATABASE_URL:
                logger.warning("DATABASE_URL is not set in production. Falling back to SQLite. This is not recommended for production.")
        return self

# 全局配置单例
settings = Settings()
