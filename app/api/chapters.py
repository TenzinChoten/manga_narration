"""Chapter ingestion and listing API endpoints."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.settings import settings
from app.db.session import get_db_session
from app.models.chapter import Chapter
from app.models.page import Page
from app.models.project import Project
from app.schemas.chapter import (
    ChapterDetailResponse,
    ChapterIngestionResponse,
    ChapterSummaryResponse,
)
from app.schemas.page import PageReorderRequest
from app.services.dependencies import get_chapter_ingestion_service, get_storage_backend
from app.services.pages.page_management import (
    InvalidPageOrderError,
    PageNotFoundError,
    delete_page,
    reorder_pages,
)
from app.services.storage.base import StorageBackend
from app.services.ingestion.chapter_ingestion import ChapterIngestionService
from app.services.ingestion.exceptions import (
    IngestionConflictError,
    IngestionValidationError,
    ProjectNotFoundError,
)
from app.services.ingestion.zip_extraction import ZipExtractionError, extract_image_uploads

router = APIRouter(prefix="/projects/{project_id}/chapters", tags=["chapters"])


def _raise_ingestion_http_error(exc: Exception) -> None:
    """Map ingestion domain errors to HTTP responses."""
    if isinstance(exc, ProjectNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    if isinstance(exc, IngestionConflictError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if isinstance(exc, (IngestionValidationError, ZipExtractionError)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    raise exc


@router.get("", response_model=list[ChapterSummaryResponse])
async def list_chapters(
    project_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> list[ChapterSummaryResponse]:
    """List chapters for a project ordered by chapter number descending."""
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    result = await session.execute(
        select(
            Chapter,
            func.count(Page.id).label("page_count"),
        )
        .outerjoin(Page, Page.chapter_id == Chapter.id)
        .where(Chapter.project_id == project_id)
        .group_by(Chapter.id)
        .order_by(Chapter.chapter_number.desc())
    )

    return [
        ChapterSummaryResponse(
            id=chapter.id,
            project_id=chapter.project_id,
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            page_count=page_count,
        )
        for chapter, page_count in result.all()
    ]


@router.get("/{chapter_id}", response_model=ChapterDetailResponse)
async def get_chapter(
    project_id: int,
    chapter_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> Chapter:
    """Retrieve a chapter with its pages."""
    result = await session.execute(
        select(Chapter)
        .options(selectinload(Chapter.pages))
        .where(
            Chapter.id == chapter_id,
            Chapter.project_id == project_id,
        )
    )
    chapter = result.scalar_one_or_none()
    if chapter is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chapter {chapter_id} not found",
        )
    return chapter


@router.post(
    "",
    response_model=ChapterIngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_chapter(
    project_id: int,
    chapter_number: int = Form(..., ge=1),
    title: str | None = Form(default=None),
    summary: str | None = Form(default=None),
    files: list[UploadFile] = File(...),
    service: ChapterIngestionService = Depends(get_chapter_ingestion_service),
) -> Chapter:
    """Import a chapter from uploaded page images."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one page image is required",
        )

    uploads: list[tuple[str, bytes]] = []
    for upload in files:
        content = await upload.read()
        uploads.append((upload.filename or "", content))

    try:
        return await service.ingest_chapter(
            project_id=project_id,
            chapter_number=chapter_number,
            title=title,
            summary=summary,
            uploads=uploads,
        )
    except Exception as exc:
        _raise_ingestion_http_error(exc)
        raise


@router.post(
    "/upload",
    response_model=ChapterIngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_chapter_zip(
    project_id: int,
    chapter_number: int = Form(..., ge=1),
    title: str | None = Form(default=None),
    summary: str | None = Form(default=None),
    file: UploadFile = File(...),
    service: ChapterIngestionService = Depends(get_chapter_ingestion_service),
) -> Chapter:
    """Import a chapter from a ZIP archive containing page images."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A .zip file is required",
        )

    zip_bytes = await file.read()
    try:
        uploads = extract_image_uploads(
            zip_bytes,
            max_archive_bytes=settings.max_zip_size_bytes,
            max_uncompressed_bytes=settings.max_zip_uncompressed_bytes,
            max_files=settings.max_pages_per_chapter,
            max_expansion_ratio=settings.max_zip_expansion_ratio,
            max_member_bytes=settings.max_page_size_bytes,
        )
        return await service.ingest_chapter(
            project_id=project_id,
            chapter_number=chapter_number,
            title=title,
            summary=summary,
            uploads=uploads,
        )
    except Exception as exc:
        _raise_ingestion_http_error(exc)
        raise


@router.delete("/{chapter_id}/pages/{page_id}", response_model=ChapterDetailResponse)
async def delete_chapter_page(
    project_id: int,
    chapter_id: int,
    page_id: int,
    session: AsyncSession = Depends(get_db_session),
    storage: StorageBackend = Depends(get_storage_backend),
) -> Chapter:
    """Delete a page and renumber the remaining pages."""
    try:
        chapter, warnings = await delete_page(
            session,
            storage,
            project_id,
            chapter_id,
            page_id,
        )
        response = ChapterDetailResponse.model_validate(chapter)
        return response.model_copy(update={"warnings": warnings})
    except PageNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.put("/{chapter_id}/pages/reorder", response_model=ChapterDetailResponse)
async def reorder_chapter_pages(
    project_id: int,
    chapter_id: int,
    payload: PageReorderRequest,
    session: AsyncSession = Depends(get_db_session),
) -> Chapter:
    """Reorder chapter pages using an explicit page ID sequence."""
    try:
        return await reorder_pages(session, project_id, chapter_id, payload.page_ids)
    except PageNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except InvalidPageOrderError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
