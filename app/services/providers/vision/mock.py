"""Mock vision provider for testing and development."""

import logging

from app.services.providers.vision.base import (
    PanelRegion,
    VisionProvider,
    VisionRequest,
    VisionResult,
)

logger = logging.getLogger(__name__)

_MOCK_PANELS = [
    PanelRegion(panel_number=0, x=0.0, y=0.0, width=1.0, height=0.45),
    PanelRegion(panel_number=1, x=0.0, y=0.5, width=1.0, height=0.45),
]


class MockVisionProvider(VisionProvider):
    """Deterministic vision provider used for tests and local development.

    Returns fixed, pre-defined results without calling any external service.
    """

    async def analyze_page(self, request: VisionRequest) -> VisionResult:
        """Return a fixed :class:`VisionResult` regardless of image content."""
        logger.debug(
            "MockVisionProvider.analyze_page called (page_number=%d, bytes=%d)",
            request.page_number,
            len(request.image_bytes),
        )
        return VisionResult(
            panels=list(_MOCK_PANELS),
            description="A mock manga page with two panels.",
            characters=["Character A", "Character B"],
            actions=["Character A speaks", "Character B reacts"],
            environment="Indoor setting",
            visual_events=["Speech bubble", "Reaction lines"],
        )
