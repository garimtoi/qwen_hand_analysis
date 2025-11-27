"""
Application configuration using Pydantic Settings
"""
from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""

    # Environment
    ENVIRONMENT: str = "development"
    PORT: int = 7000

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://pokervod:password@localhost:5432/pokervod"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost",
        "http://127.0.0.1:3000"
    ]

    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # Search
    SEARCH_MIN_QUERY_LENGTH: int = 2
    AUTOCOMPLETE_LIMIT: int = 10

    # Streaming
    STREAM_BASE_URL: str = "http://localhost/hls"

    # File paths
    NAS_MOUNT_PATH: str = "/mnt/archive"
    CACHE_DIR: str = "/var/cache/pokervod"

    # Feature flags
    ENABLE_ANALYTICS: bool = True
    ENABLE_RATE_LIMITING: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance"""
    return Settings()


# Global settings instance
settings = get_settings()
