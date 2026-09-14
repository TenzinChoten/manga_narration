"""Media serving for stored page images."""

from pathlib import PurePosixPath

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.config.settings import settings

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/{file_path:path}")
async def serve_media(file_path: str) -> FileResponse:
    """Serve a stored page image from the local storage root."""
    normalized = PurePosixPath(file_path)
    if not file_path.startswith("projects/"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found",
        )
    if ".." in normalized.parts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found",
        )

    full_path = (settings.storage_root_path / normalized).resolve()
    root = settings.storage_root_path.resolve()
    if not full_path.is_relative_to(root) or not full_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found",
        )

    return FileResponse(full_path)
