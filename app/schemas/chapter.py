"""Pydantic schemas for Chapter."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChapterCreate(BaseModel):
    """Payload for creating a chapter (API in a future step)."""

    chapter_number: int = Field(..., ge=1)
    title: str | None = Field(default=None, max_length=255)
    summary: str | None = None


class PageIngestionResponse(BaseModel):
    """Page metadata returned after chapter ingestion."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    page_number: int
    width: int | None
    height: int | None
    image_path: str


class ChapterIngestionResponse(BaseModel):
    """Chapter and imported pages returned after ingestion."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_number: int
    title: str | None
    summary: str | None
    pages: list[PageIngestionResponse]


class ChapterSummaryResponse(BaseModel):
    """Chapter summary for project chapter lists."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_number: int
    title: str | None
    page_count: int


class ChapterDetailResponse(BaseModel):
    """Chapter with pages for detail views."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_number: int
    title: str | None
    summary: str | None
    pages: list[PageIngestionResponse]
    # [Reason] Surface non-fatal delete issues without rolling back DB changes.
    warnings: list[str] = Field(default_factory=list)


class ChapterResponse(BaseModel):
    """Chapter returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_number: int
    title: str | None
    summary: str | None
    created_at: datetime
    updated_at: datetime
