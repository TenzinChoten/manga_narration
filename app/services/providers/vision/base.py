"""Vision provider interface and normalized request/result models."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PanelRegion:
    """Bounding box of a detected manga panel.

    Coordinates are **normalized floats in the range [0.0, 1.0]** relative to
    the full page image dimensions (same convention as :class:`OCRBlock`).
    """

    panel_number: int
    """Reading-order index of this panel (0-based)."""

    x: float
    """Left edge of the panel bounding box."""

    y: float
    """Top edge of the panel bounding box."""

    width: float
    """Width of the panel as a fraction of the image width."""

    height: float
    """Height of the panel as a fraction of the image height."""


@dataclass(frozen=True, slots=True)
class VisionRequest:
    """Input to a vision analysis call."""

    image_bytes: bytes
    """Raw image bytes for the manga page."""

    mime_type: str
    """MIME type of the image (e.g. ``"image/jpeg"``)."""

    page_number: int
    """1-based page number within the chapter (used for logging/context)."""


@dataclass(frozen=True, slots=True)
class VisionResult:
    """Normalized visual analysis output for a single manga page.

    Provider-specific response formats must never be exposed through this type.
    """

    panels: list[PanelRegion] = field(default_factory=list)
    """Detected panel regions in reading order."""

    description: str | None = None
    """High-level description of the page content."""

    characters: list[str] = field(default_factory=list)
    """Names or descriptions of characters detected on the page."""

    actions: list[str] = field(default_factory=list)
    """Actions or events occurring in the page (e.g. ``"Character runs"``.)"""

    environment: str | None = None
    """Description of the setting or environment depicted."""

    visual_events: list[str] = field(default_factory=list)
    """Notable visual events such as sound effects or motion lines."""


class VisionProvider(ABC):
    """Interface every vision analysis provider must satisfy."""

    @abstractmethod
    async def analyze_page(self, request: VisionRequest) -> VisionResult:
        """Perform visual analysis of a manga page image.

        Args:
            request: Encapsulates image bytes, MIME type, and page context.

        Returns:
            Normalized :class:`VisionResult`; never a vendor-specific object.

        Raises:
            :exc:`~app.services.providers.base.ProviderError`:
                When the provider cannot process the image.
        """
