"""Mock OCR provider for testing and development."""

import logging

from app.services.providers.ocr.base import OCRBlock, OCRProvider, OCRResult

logger = logging.getLogger(__name__)

# Deterministic fake blocks returned for every image.
_MOCK_BLOCKS = [
    OCRBlock(
        text="Mock dialogue line one.",
        x=0.05,
        y=0.10,
        width=0.40,
        height=0.08,
        confidence=0.99,
        sequence=0,
    ),
    OCRBlock(
        text="Mock dialogue line two.",
        x=0.05,
        y=0.55,
        width=0.40,
        height=0.08,
        confidence=0.97,
        sequence=1,
    ),
]

_MOCK_FULL_TEXT = "\n".join(block.text for block in _MOCK_BLOCKS)


class MockOCRProvider(OCRProvider):
    """Deterministic OCR provider used for tests and local development.

    Returns fixed, pre-defined results without calling any external service.
    """

    async def extract_text(
        self,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
    ) -> OCRResult:
        """Return a fixed :class:`OCRResult` regardless of image content."""
        logger.debug(
            "MockOCRProvider.extract_text called (mime_type=%s, bytes=%d)",
            mime_type,
            len(image_bytes),
        )
        return OCRResult(full_text=_MOCK_FULL_TEXT, blocks=list(_MOCK_BLOCKS))
