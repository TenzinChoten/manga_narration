"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config.settings import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.db.session import engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup and shutdown resources."""
    configure_logging()
    logger.info("Starting %s (environment=%s)", settings.app_name, settings.environment)
    yield
    await engine.dispose()
    logger.info("Database engine disposed; shutdown complete")


def create_app() -> FastAPI:
    """Application factory for production and test use."""
    app = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
    )
    # [Reason] Allow the Next.js frontend to call the API during local development.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
