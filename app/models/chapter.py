"""Chapter model — ordered content within a project."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.narration import Narration
    from app.models.page import Page
    from app.models.project import Project


class Chapter(TimestampMixin, Base):
    """A chapter belonging to exactly one project."""

    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    chapter_number: Mapped[int] = mapped_column(nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship(back_populates="chapters")
    pages: Mapped[list[Page]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Page.page_number",
    )
    # [Reason] Disambiguate join — events also has composite FK via project_id.
    events: Mapped[list[Event]] = relationship(
        back_populates="chapter",
        foreign_keys="Event.chapter_id",
    )
    narrations: Mapped[list[Narration]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Narration.scene_number",
    )

    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "chapter_number",
            name="uq_chapters_project_id_chapter_number",
        ),
        # [Reason] Enables composite FK from events(project_id, chapter_id) for project isolation.
        UniqueConstraint("project_id", "id", name="uq_chapters_project_id_id"),
        Index("ix_chapters_project_id_chapter_number", "project_id", "chapter_number"),
    )
