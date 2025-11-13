"""Entry point for the Clinic AI Assistant backend service."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from backend.cache.redis_client import close_redis_client, get_redis_client
from backend.config.settings import get_settings
from backend.db.database import engine

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown events."""

    app.state.settings = settings
    app.state.db_engine = engine

    redis_client = get_redis_client()
    app.state.redis = redis_client
    try:
        await redis_client.ping()
        logger.info("Connected to Redis instance")
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.warning("Redis ping failed: %s", exc)

    try:
        yield
    finally:
        await close_redis_client()
        try:
            await engine.dispose()
        except Exception as exc:  # pragma: no cover - defensive logging
            logger.warning("Engine disposal failed: %s", exc)
        logger.info("Application shutdown complete")


app = FastAPI(
    title=f"{settings.ai_assistant_name} Backend",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Simple health check endpoint."""

    return {"status": "ok"}


@app.get("/status", tags=["health"])
async def status() -> dict[str, Any]:
    """Return basic runtime metadata for diagnostics."""

    return {
        "service": settings.ai_assistant_name,
        "environment": settings.environment,
        "city": settings.clinic_city,
        "debug": settings.debug,
    }


__all__ = ["app"]
