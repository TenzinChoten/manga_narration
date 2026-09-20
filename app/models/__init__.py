"""SQLAlchemy ORM models — import all models so Alembic discovers metadata."""

from app.db.base import Base
from app.models.chapter import Chapter
from app.models.character import Character
from app.models.dialogue import Dialogue
from app.models.event import Event
from app.models.location import Location
from app.models.narration import Narration
from app.models.ocr import OCRBlock, PageOCR
from app.models.organization import Organization
from app.models.page import Page
from app.models.panel import Panel
from app.models.project import Project
from app.models.terminology import Terminology

__all__ = [
    "Base",
    "Chapter",
    "Character",
    "Dialogue",
    "Event",
    "Location",
    "Narration",
    "OCRBlock",
    "Organization",
    "Page",
    "PageOCR",
    "Panel",
    "Project",
    "Terminology",
]
