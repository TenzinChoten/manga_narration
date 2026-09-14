"""Page model — a single manga page within a chapter."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.chapter import Chapter
    from app.models.panel import Panel


class Page(CreatedAtMixin, Base):
    """Reference to a page image and its dimensions (no binary storage)."""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(primary_key=True)
    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
    )
    page_number: Mapped[int] = mapped_column(nullable=False)
    image_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)

    chapter: Mapped[Chapter] = relationship(back_populates="pages")
    panels: Mapped[list[Panel]] = relationship(
        back_populates="page",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Panel.panel_number",
    )

    __table_args__ = (
        UniqueConstraint(
            "chapter_id",
            "page_number",
            name="uq_pages_chapter_id_page_number",
        ),
        Index("ix_pages_chapter_id_page_number", "chapter_id", "page_number"),
    )
