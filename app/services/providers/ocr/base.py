"""OCR provider interface and normalized result models."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class OCRBlock:
    """A single region of detected text on a page image.

    Coordinates (x, y, width, height) are **normalized floats in the range
    [0.0, 1.0]** relative to the full image width and height respectively.
    This keeps the result agnostic of the source image resolution and avoids
    leaking pixel-space vendor formats into the application.

    Example — a block covering the left half of a page:
        OCRBlock(text="Hello", x=0.0, y=0.0, width=0.5, height=0.1, ...)
    """

    text: str
    """Extracted text content of this block."""

    x: float
    """Left edge of the bounding box (0.0 = left edge of image)."""

    y: float
    """Top edge of the bounding box (0.0 = top edge of image)."""

    width: float
    """Width of the bounding box as a fraction of image width."""

    height: float
    """Height of the bounding box as a fraction of image height."""

    confidence: float | None
    """Provider confidence score in [0.0, 1.0], or None if unavailable."""

    sequence: int
    """Reading-order index (0-based) within the page."""


@dataclass(frozen=True, slots=True)
class OCRResult:
    """Normalized OCR output for a single manga page image.

    Provider-specific response formats must never be exposed through this type.
    """

    full_text: str
    """All extracted text concatenated in reading order."""

    blocks: list[OCRBlock] = field(default_factory=list)
    """Individual text regions ordered by ``sequence``."""


class OCRProvider(ABC):
    """Interface every OCR provider implementation must satisfy."""

    @abstractmethod
    async def extract_text(
        self,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
    ) -> OCRResult:
        """Extract text from a manga page image.

        Args:
            image_bytes: Raw image bytes (JPEG, PNG, or WebP).
            mime_type: MIME type hint for the image bytes.

        Returns:
            Normalized :class:`OCRResult`; never a vendor-specific object.

        Raises:
            :exc:`~app.services.providers.base.ProviderError`:
                When the provider cannot process the image.
        """
