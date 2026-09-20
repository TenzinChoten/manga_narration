"""Mock narration provider for testing and development."""

import logging

from app.services.providers.narration.base import (
    NarrationContext,
    NarrationProvider,
    NarrationResult,
)

logger = logging.getLogger(__name__)

_MOCK_TEXT = (
    "Scene 1: In this panel, our heroes face an unexpected challenge. "
    "The tension is palpable as Character A confronts Character B.\n"
    "Scene 2: The conflict reaches its peak — with a dramatic resolution "
    "that sets the stage for the next chapter."
)


class MockNarrationProvider(NarrationProvider):
    """Deterministic narration provider used for tests and local development.

    Returns fixed, pre-defined results without calling any external service.
    """

    async def generate_narration(self, context: NarrationContext) -> NarrationResult:
        """Return a fixed :class:`NarrationResult` regardless of context."""
        logger.debug(
            "MockNarrationProvider.generate_narration called "
            "(panels=%d, dialogues=%d)",
            len(context.panel_descriptions),
            len(context.dialogues),
        )
        return NarrationResult(
            text=_MOCK_TEXT,
            scene_count=2,
            metadata={"provider": "mock", "model": "none"},
        )
