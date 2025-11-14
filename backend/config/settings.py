"""Application configuration management."""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration values loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    gemini_api_key: str = Field(..., alias="GEMINI_API_KEY")
    telegram_client_token: str = Field(..., alias="TELEGRAM_CLIENT_TOKEN")
    telegram_admin_token: str = Field(..., alias="TELEGRAM_ADMIN_TOKEN")
    db_url: str = Field(..., alias="DB_URL")
    redis_url: str = Field(..., alias="REDIS_URL")

    ai_assistant_name: str = Field(
        default="Clinic AI Assistant",
        alias="AI_ASSISTANT_NAME",
    )
    clinic_city: str = Field(default="Springfield", alias="CLINIC_CITY")

    debug: bool = Field(default=False, alias="DEBUG")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    enable_telegram: bool = Field(default=True, alias="ENABLE_TELEGRAM")
    enable_metrics: bool = Field(default=False, alias="ENABLE_METRICS")
    enable_langdetect: bool = Field(default=False, alias="ENABLE_LANGDETECT")
    enable_fasttext: bool = Field(default=False, alias="ENABLE_FASTTEXT")
    uvicorn_reload: bool = Field(default=True, alias="UVICORN_RELOAD")

    knowledge_base_path: str = Field(default="knowledge", alias="KNOWLEDGE_BASE_PATH")
    allowed_hosts: List[str] = Field(default_factory=lambda: ["*"], alias="ALLOWED_HOSTS")

    uvicorn_host: str = Field(default="0.0.0.0", alias="UVICORN_HOST")
    uvicorn_port: int = Field(default=8000, alias="UVICORN_PORT")


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance to avoid repeated environment parsing."""

    return Settings()


__all__ = ["Settings", "get_settings"]
