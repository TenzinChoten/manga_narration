"""Pydantic schemas for OCR database persistence."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class OCRBlockBase(BaseModel):
    """Base schema for an OCR block."""

    text: str
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)
    width: float = Field(..., ge=0.0, le=1.0)
    height: float = Field(..., ge=0.0, le=1.0)
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    sequence: int
    meta: dict[str, Any] | None = Field(None, validation_alias="meta", serialization_alias="metadata")

    model_config = ConfigDict(populate_by_name=True)


class OCRBlockCreate(OCRBlockBase):
    """Schema for creating an OCR block."""


class OCRBlockResponse(OCRBlockBase):
    """Schema for returning an OCR block."""

    id: int
    page_ocr_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PageOCRBase(BaseModel):
    """Base schema for a PageOCR result."""

    provider: str
    model: str
    full_text: str
    status: str
    meta: dict[str, Any] | None = Field(None, validation_alias="meta", serialization_alias="metadata")

    model_config = ConfigDict(populate_by_name=True)


class PageOCRCreate(PageOCRBase):
    """Schema for creating a PageOCR record."""


class PageOCRResponse(PageOCRBase):
    """Schema for returning a PageOCR record."""

    id: int
    page_id: int
    created_at: datetime
    updated_at: datetime
    blocks: list[OCRBlockResponse] = []

    model_config = ConfigDict(from_attributes=True)
