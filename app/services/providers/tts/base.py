"""TTS provider interface and normalized request/result models."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class TTSRequest:
    """Input for a text-to-speech synthesis call."""

    text: str
    """Narration script to be synthesised into audio."""

    voice_id: str | None = None
    """Optional provider-specific voice identifier.

    When ``None``, the provider uses its own default voice.
    The application must never hard-code vendor voice IDs here.
    """

    speed: float = 1.0
    """Playback speed multiplier (1.0 = normal speed)."""


@dataclass(frozen=True, slots=True)
class TTSResult:
    """Normalized TTS synthesis output.

    Exactly one of ``audio_path`` or ``audio_bytes`` should be populated,
    depending on whether the provider streams bytes or writes to a file.

    Provider-specific response formats must never be exposed through this type.
    """

    audio_path: str | None
    """Absolute or storage-relative path to the generated audio file, or ``None``."""

    audio_bytes: bytes | None
    """Raw audio bytes if the provider returned in-memory audio, or ``None``."""

    duration_seconds: float | None
    """Duration of the generated audio in seconds, or ``None`` if unavailable."""

    provider_metadata: dict[str, object] = field(default_factory=dict)
    """Provider-neutral metadata (e.g. character count, request ID).

    Keys and values must be JSON-serialisable and provider-neutral.
    """


class TTSProvider(ABC):
    """Interface every TTS provider implementation must satisfy."""

    @abstractmethod
    async def synthesize(self, request: TTSRequest) -> TTSResult:
        """Convert narration text to audio.

        Args:
            request: Encapsulates text, voice preferences, and speed.

        Returns:
            Normalized :class:`TTSResult`; never a vendor-specific object.

        Raises:
            :exc:`~app.services.providers.base.ProviderError`:
                When the provider cannot synthesise audio.
        """
