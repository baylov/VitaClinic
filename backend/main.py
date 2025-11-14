"""Entry point for the Clinic AI Assistant backend service."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import async_sessionmaker

from backend.api.router import api_router
from backend.cache.redis_client import close_redis_client, get_redis_client
from backend.config.settings import get_settings, Settings
from backend.core.gemini_agent import HumanLikeAssistant
from backend.db.database import engine


def setup_logging(log_level: str) -> None:
    """Configure structured logging based on settings."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown events."""
    logger = logging.getLogger(__name__)

    # Load settings once at startup
    settings: Settings = app.state.settings
    logger.info("Starting application with environment: %s", settings.environment)

    # Initialize database session factory
    db_sessionmaker = async_sessionmaker(
        bind=engine,
        expire_on_commit=False,
        autoflush=False,
    )
    app.state.db_sessionmaker = db_sessionmaker
    logger.info("Initialized database session factory")

    # Initialize Redis connection
    redis_client = get_redis_client()
    app.state.redis = redis_client
    try:
        await redis_client.ping()
        logger.info("Connected to Redis instance")
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.warning("Redis ping failed: %s", exc)

    # Initialize Gemini assistant
    try:
        assistant = HumanLikeAssistant()
        app.state.assistant = assistant
        logger.info("Initialized Gemini HumanLikeAssistant")
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.error("Failed to initialize Gemini assistant: %s", exc)
        app.state.assistant = None

    # Initialize localization manager (placeholder for localization ticket)
    app.state.localization = None
    logger.debug("Localization manager placeholder registered")

    try:
        yield
    finally:
        await close_redis_client()
        try:
            await engine.dispose()
        except Exception as exc:  # pragma: no cover - defensive logging
            logger.warning("Engine disposal failed: %s", exc)
        logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    logger = logging.getLogger(__name__)

    # Load settings
    settings = get_settings()
    setup_logging(settings.log_level)

    # Create app with lifespan management
    app = FastAPI(
        title=f"{settings.ai_assistant_name} Backend",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Store settings in app state for use during lifespan
    app.state.settings = settings

    # Register CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_hosts,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # TODO: Register localization middleware (pending localization ticket)
    # TODO: Register error handling middleware (pending error handling ticket)

    # Include API router
    app.include_router(api_router)

    logger.info("FastAPI application created successfully")
    return app


# Create the app instance at module level for uvicorn
app = create_app()


def main() -> None:
    """Run the application via uvicorn with settings-based configuration."""
    settings = get_settings()
    logger = logging.getLogger(__name__)

    logger.info(
        "Starting uvicorn server on %s:%s",
        settings.uvicorn_host,
        settings.uvicorn_port,
    )

    uvicorn.run(
        app="backend.main:app",
        host=settings.uvicorn_host,
        port=settings.uvicorn_port,
        reload=settings.uvicorn_reload,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()


__all__ = ["app", "create_app", "main"]
