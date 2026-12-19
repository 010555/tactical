"""FastAPI application factory and entry point."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api.health import router as health_router
from app.config import Settings, get_settings
from app.logging import configure_logging, restore_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Configure process logging and manage application startup/shutdown."""

    settings: Settings = app.state.settings
    logging_state = configure_logging(settings.log_level)
    try:
        logger.info("Tactical backend starting")
        try:
            yield
        finally:
            logger.info("Tactical backend stopped")
    finally:
        restore_logging(logging_state)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""

    application = FastAPI(
        title="Tactical API",
        version=__version__,
        lifespan=lifespan,
    )
    application.state.settings = settings or get_settings()
    application.include_router(health_router)
    return application


app = create_app()
