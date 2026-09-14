"""Pydantic schemas for page management."""

from pydantic import BaseModel, Field


class PageReorderRequest(BaseModel):
    """Ordered list of page IDs defining the new chapter page sequence."""

    page_ids: list[int] = Field(..., min_length=1)
