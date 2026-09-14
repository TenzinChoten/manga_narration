"""Event model — project-scoped story events."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, ForeignKeyConstraint, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.chapter import Chapter
    from app.models.project import Project


class Event(TimestampMixin, Base):
    """A story event scoped to a project, optionally linked to a chapter."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    chapter_id: Mapped[int | None] = mapped_column(
        ForeignKey("chapters.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    importance: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )

    project: Mapped[Project] = relationship(back_populates="events")
    chapter: Mapped[Chapter | None] = relationship(
        back_populates="events",
        foreign_keys=[chapter_id],
    )

    __table_args__ = (
        # [Reason] Enforce chapter belongs to the same project when chapter_id is set.
        ForeignKeyConstraint(
            ["project_id", "chapter_id"],
            ["chapters.project_id", "chapters.id"],
            name="fk_events_project_id_chapter_id",
            ondelete="SET NULL",
        ),
        Index("ix_events_project_id_chapter_id", "project_id", "chapter_id"),
    )
