"""Dialogue model — text extracted from a panel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin

if TYPE_CHECKING:
    from app.models.character import Character
    from app.models.panel import Panel


class Dialogue(CreatedAtMixin, Base):
    """Dialogue or text associated with a panel."""

    __tablename__ = "dialogues"

    id: Mapped[int] = mapped_column(primary_key=True)
    panel_id: Mapped[int] = mapped_column(
        ForeignKey("panels.id", ondelete="CASCADE"),
        nullable=False,
    )
    character_id: Mapped[int | None] = mapped_column(
        ForeignKey("characters.id", ondelete="SET NULL"),
        nullable=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    dialogue_type: Mapped[str] = mapped_column(String(64), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
    )

    panel: Mapped[Panel] = relationship(back_populates="dialogues")
    character: Mapped[Character | None] = relationship(back_populates="dialogues")

    __table_args__ = (Index("ix_dialogues_panel_id_sequence", "panel_id", "sequence"),)
