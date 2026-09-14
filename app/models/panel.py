"""Panel model — detected panel region on a page."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.dialogue import Dialogue
    from app.models.page import Page


class Panel(CreatedAtMixin, Base):
    """A panel bounding box with optional AI analysis metadata."""

    __tablename__ = "panels"

    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(
        ForeignKey("pages.id", ondelete="CASCADE"),
        nullable=False,
    )
    panel_number: Mapped[int] = mapped_column(nullable=False)
    x: Mapped[int] = mapped_column(Integer, nullable=False)
    y: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    analysis: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    page: Mapped[Page] = relationship(back_populates="panels")
    dialogues: Mapped[list[Dialogue]] = relationship(
        back_populates="panel",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Dialogue.sequence",
    )

    __table_args__ = (
        UniqueConstraint(
            "page_id",
            "panel_number",
            name="uq_panels_page_id_panel_number",
        ),
        Index("ix_panels_page_id_panel_number", "page_id", "panel_number"),
    )
