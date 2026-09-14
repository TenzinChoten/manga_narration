"""Narration model — generated YouTube-style narration scenes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Index, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.chapter import Chapter
    from app.models.panel import Panel


class Narration(TimestampMixin, Base):
    """A narration scene within a chapter."""

    __tablename__ = "narrations"

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
    )
    scene_number: Mapped[int] = mapped_column(nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    panel_start_id: Mapped[int | None] = mapped_column(
        ForeignKey("panels.id", ondelete="SET NULL"),
        nullable=True,
    )
    panel_end_id: Mapped[int | None] = mapped_column(
        ForeignKey("panels.id", ondelete="SET NULL"),
        nullable=True,
    )
    metadata_: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )

    chapter: Mapped[Chapter] = relationship(back_populates="narrations")
    panel_start: Mapped[Panel | None] = relationship(
        foreign_keys=[panel_start_id],
    )
    panel_end: Mapped[Panel | None] = relationship(
        foreign_keys=[panel_end_id],
    )

    __table_args__ = (
        UniqueConstraint(
            "chapter_id",
            "scene_number",
            name="uq_narrations_chapter_id_scene_number",
        ),
        Index("ix_narrations_chapter_id_scene_number", "chapter_id", "scene_number"),
    )
