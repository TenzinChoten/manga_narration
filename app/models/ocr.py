"""OCR database models for persisting OCR provider output."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.page import Page


class PageOCR(TimestampMixin, Base):
    """Represents one OCR processing result for a page."""

    __tablename__ = "page_ocr"

    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(
        ForeignKey("pages.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    model: Mapped[str] = mapped_column(String(255), nullable=False)
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    meta: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )

    page: Mapped[Page] = relationship()
    blocks: Mapped[list[OCRBlock]] = relationship(
        back_populates="page_ocr",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="OCRBlock.sequence",
    )

    __table_args__ = (
        UniqueConstraint(
            "page_id",
            "provider",
            "model",
            name="uq_page_ocr_page_provider_model",
        ),
        Index("ix_page_ocr_page_id", "page_id"),
    )


class OCRBlock(CreatedAtMixin, Base):
    """Represents an individual text detection block from OCR."""

    __tablename__ = "ocr_blocks"

    id: Mapped[int] = mapped_column(primary_key=True)
    page_ocr_id: Mapped[int] = mapped_column(
        ForeignKey("page_ocr.id", ondelete="CASCADE"),
        nullable=False,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    x: Mapped[float] = mapped_column(Float, nullable=False)
    y: Mapped[float] = mapped_column(Float, nullable=False)
    width: Mapped[float] = mapped_column(Float, nullable=False)
    height: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Provider's deterministic detection sequence, NOT semantic reading order
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    
    meta: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )

    page_ocr: Mapped[PageOCR] = relationship(back_populates="blocks")

    __table_args__ = (
        CheckConstraint("x >= 0.0 AND x <= 1.0", name="chk_ocr_blocks_x"),
        CheckConstraint("y >= 0.0 AND y <= 1.0", name="chk_ocr_blocks_y"),
        CheckConstraint("width >= 0.0 AND width <= 1.0", name="chk_ocr_blocks_w"),
        CheckConstraint("height >= 0.0 AND height <= 1.0", name="chk_ocr_blocks_h"),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0)",
            name="chk_ocr_blocks_confidence",
        ),
        Index("ix_ocr_blocks_page_ocr_id", "page_ocr_id"),
    )
