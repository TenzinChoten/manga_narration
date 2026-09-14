"""Root API router — mount feature routers here to keep main.py thin."""

from fastapi import APIRouter

from app.api.chapters import router as chapters_router
from app.api.health import router as health_router
from app.api.media import router as media_router
from app.api.projects import router as projects_router

api_router = APIRouter()
api_router.include_router(health_router)
# [Reason] Project routes live under /api/projects per Step 2 API spec.
api_router.include_router(projects_router, prefix="/api")
api_router.include_router(chapters_router, prefix="/api")
api_router.include_router(media_router, prefix="/api")
