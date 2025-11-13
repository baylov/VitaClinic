"""Redis connection utilities."""

from __future__ import annotations

import logging
from typing import Optional

import redis.asyncio as redis

from backend.config.settings import get_settings

logger = logging.getLogger(__name__)

_redis_client: Optional[redis.Redis] = None


def get_redis_client() -> redis.Redis:
    """Return a cached Redis client instance backed by a connection pool."""

    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
        logger.debug("Initialized Redis client for %s", settings.redis_url)
    return _redis_client


async def close_redis_client() -> None:
    """Close the Redis client and reset the cached instance."""

    global _redis_client
    if _redis_client is not None:
        try:
            await _redis_client.aclose()
            logger.debug("Closed Redis client")
        finally:
            _redis_client = None


__all__ = ["get_redis_client", "close_redis_client"]
