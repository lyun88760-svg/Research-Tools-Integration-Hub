from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    # App
    APP_NAME: str = "科研助手-工具集成平台"
    DEBUG: bool = True

    # Database - SQLite (default)
    # Override with DATABASE_URL env var if using other databases
    DATABASE_URL: str = ""

    # SQLite specific
    SQLite_DB_PATH: str = str(Path(__file__).parent.parent.parent / "data" / "research_tools.db")

    # Redis (optional, for caching)
    REDIS_URL: str = "redis://localhost:6379/0"

    # Meilisearch (for full-text search)
    MEILISEARCH_URL: str = "http://localhost:7700"
    MEILISEARCH_KEY: str = ""

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # GitHub
    GITHUB_TOKEN: Optional[str] = None

    # OpenAI (for RAG embeddings)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_BASE: str = "https://api.openai.com/v1"  # Can be overridden for compatible APIs (e.g., Zhipu AI)
    OPENAI_MODEL: str = "gpt-4"
    EMBEDDING_MODEL: str = "text-embedding-ada-002"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
