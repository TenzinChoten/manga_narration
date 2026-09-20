import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.chapter import Chapter
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectSummaryResponse,
    ProjectUpdate,
)
from app.services.dependencies import get_storage_backend
from app.services.storage.base import StorageBackend

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    payload: ProjectCreate,
    session: AsyncSession = Depends(get_db_session),
) -> Project:
    """Create a new manga project."""
    project = Project(name=payload.name, description=payload.description)
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project


@router.get("", response_model=list[ProjectSummaryResponse])
async def list_projects(
    session: AsyncSession = Depends(get_db_session),
) -> list[ProjectSummaryResponse]:
    """List all projects with chapter counts."""
    result = await session.execute(
        select(
            Project,
            func.count(Chapter.id).label("chapter_count"),
        )
        .outerjoin(Chapter, Chapter.project_id == Project.id)
        .group_by(Project.id)
        .order_by(Project.id)
    )

    return [
        ProjectSummaryResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            created_at=project.created_at,
            updated_at=project.updated_at,
            chapter_count=chapter_count,
        )
        for project, chapter_count in result.all()
    ]


@router.get("/{project_id}", response_model=ProjectSummaryResponse)
async def get_project(
    project_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> ProjectSummaryResponse:
    """Retrieve a single project by ID."""
    result = await session.execute(
        select(
            Project,
            func.count(Chapter.id).label("chapter_count"),
        )
        .outerjoin(Chapter, Chapter.project_id == Project.id)
        .where(Project.id == project_id)
        .group_by(Project.id)
    )
    row = result.one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    project, chapter_count = row
    return ProjectSummaryResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        chapter_count=chapter_count,
    )


@router.patch("/{project_id}", response_model=ProjectSummaryResponse)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> ProjectSummaryResponse:
    """Update an existing project's name or description."""
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    if update_data:
        for field, value in update_data.items():
            setattr(project, field, value)
        await session.commit()
        await session.refresh(project)

    count_result = await session.execute(
        select(func.count(Chapter.id)).where(Chapter.project_id == project_id)
    )
    chapter_count = count_result.scalar_one()

    return ProjectSummaryResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        chapter_count=chapter_count,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    session: AsyncSession = Depends(get_db_session),
    storage: StorageBackend = Depends(get_storage_backend),
) -> None:
    """Delete a project, its cascaded database records, and stored files."""
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    await session.delete(project)
    await session.commit()

    project_directory = f"projects/{project_id}"
    try:
        await asyncio.to_thread(storage.delete_directory, project_directory)
    except Exception as exc:
        logger.warning(
            "Failed to delete storage directory %s for project %s: %s",
            project_directory,
            project_id,
            exc,
        )
