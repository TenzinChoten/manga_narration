"""Mock TTS provider for testing and development."""

import logging

from app.services.providers.tts.base import TTSProvider, TTSRequest, TTSResult

logger = logging.getLogger(__name__)

_MOCK_AUDIO = b"mock-audio-bytes"
_MOCK_DURATION = 5.0


class MockTTSProvider(TTSProvider):
    """Deterministic TTS provider used for tests and local development.

    Returns fixed, pre-defined results without calling any external service.
    """

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        """Return a fixed :class:`TTSResult` regardless of text content."""
        logger.debug(
            "MockTTSProvider.synthesize called (text_length=%d, voice_id=%s)",
            len(request.text),
            request.voice_id,
        )
        return TTSResult(
            audio_path=None,
            audio_bytes=_MOCK_AUDIO,
            duration_seconds=_MOCK_DURATION,
            provider_metadata={"provider": "mock", "model": "none"},
        )
