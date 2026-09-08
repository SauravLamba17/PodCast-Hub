import os
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Podcast Hub"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Async SQLite by default
    DATABASE_URL: str = "sqlite+aiosqlite:///podhub.db"
    
    # Ingestion & network settings
    RSS_FETCH_TIMEOUT_SECONDS: float = 15.0
    ITUNES_API_TIMEOUT_SECONDS: float = 10.0
    DEFAULT_SEARCH_LIMIT: int = 24
    
    # Template and static paths
    TEMPLATES_DIR: str = "templates"
    STATIC_DIR: str = "static"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
