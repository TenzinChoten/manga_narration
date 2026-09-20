"""Narration provider interface and normalized request/result models."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class NarrationContext:
    """Structured input for narration generation.

    Collects the semantic context of one or more panels so that the provider
    can synthesize a coherent YouTube-style narration without needing access
    to raw image bytes.
    """

    panel_descriptions: list[str]
    """Visual descriptions of each panel, in reading order."""

    dialogues: list[str]
    """Dialogue lines extracted from the panels, in reading order."""

    characters: list[str] = field(default_factory=list)
    """Character names or identifiers present in this scene."""

    chapter_title: str | None = None
    """Optional chapter title for narrative context."""

    tone: str | None = None
    """Desired narrative tone (e.g. ``"dramatic"``, ``"comedic"``)."""


@dataclass(frozen=True, slots=True)
class NarrationResult:
    """Normalized narration generation output.

    Provider-specific response formats must never be exposed through this type.
    """

    text: str
    """Full narration script ready for text-to-speech synthesis."""

    scene_count: int
    """Number of distinct narration scenes contained in ``text``."""

    metadata: dict[str, object] = field(default_factory=dict)
    """Provider-neutral metadata (e.g. token counts, model hints).

    Keys and values must be JSON-serialisable and provider-neutral.
    """


class NarrationProvider(ABC):
    """Interface every narration generation provider must satisfy."""

    @abstractmethod
    async def generate_narration(self, context: NarrationContext) -> NarrationResult:
        """Generate a narration script from structured manga context.

        Args:
            context: Semantic context describing the panels and story.

        Returns:
            Normalized :class:`NarrationResult`; never a vendor-specific object.

        Raises:
            :exc:`~app.services.providers.base.ProviderError`:
                When the provider cannot generate a narration.
        """
