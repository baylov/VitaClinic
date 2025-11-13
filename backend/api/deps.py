"""Shared dependency injection utilities for FastAPI endpoints."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession

from backend.cache.redis_client import get_redis_client
from backend.db.database import AsyncSessionLocal


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a SQLAlchemy session to request handlers."""

    async with AsyncSessionLocal() as session:
        yield session


async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    """Provide a shared Redis client instance."""

    yield get_redis_client()


__all__ = ["get_db_session", "get_redis"]
