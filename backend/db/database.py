"""Database utilities and session management."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

from backend.config.settings import get_settings

settings = get_settings()

engine: AsyncEngine = create_async_engine(
    settings.db_url,
    echo=settings.debug,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autoflush=False,
)

Base = declarative_base()


__all__ = ["engine", "AsyncSession", "AsyncSessionLocal", "Base"]
