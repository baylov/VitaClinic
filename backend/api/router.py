"""Aggregated API router with health check endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health(request: Request) -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


@router.get("/status")
async def status(request: Request) -> dict[str, Any]:
    """Return basic runtime metadata for diagnostics."""
    settings = request.app.state.settings
    return {
        "service": settings.ai_assistant_name,
        "environment": settings.environment,
        "city": settings.clinic_city,
        "debug": settings.debug,
    }


api_router = router


__all__ = ["api_router"]
