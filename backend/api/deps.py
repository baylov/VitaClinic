"""Shared dependency injection utilities for FastAPI endpoints."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import redis.asyncio as redis
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession


async def get_db_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """Provide a SQLAlchemy session to request handlers."""
    db_sessionmaker = request.app.state.db_sessionmaker
    async with db_sessionmaker() as session:
        yield session


async def get_redis(request: Request) -> AsyncGenerator[redis.Redis, None]:
    """Provide a shared Redis client instance."""
    yield request.app.state.redis


__all__ = ["get_db_session", "get_redis"]
