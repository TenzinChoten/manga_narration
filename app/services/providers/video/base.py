"""Video renderer interface and normalized request/result models."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PanelTiming:
    """Timing specification for a single panel within the rendered video."""

    panel_number: int
    """0-based index of the panel within the chapter."""

    start_seconds: float
    """Time in seconds at which this panel appears in the video."""

    end_seconds: float
    """Time in seconds at which this panel's segment ends."""


@dataclass(frozen=True, slots=True)
class ZoomPan:
    """Ken-Burns-style zoom/pan instruction for a single panel segment.

    Coordinates are **normalized floats in the range [0.0, 1.0]** relative to
    the source image dimensions, consistent with other provider coordinate
    conventions in this codebase.
    """

    x: float
    """Horizontal centre of the crop region (0.0 = left, 1.0 = right)."""

    y: float
    """Vertical centre of the crop region (0.0 = top, 1.0 = bottom)."""

    scale: float
    """Zoom scale factor (1.0 = full image, 2.0 = 2× zoom)."""


@dataclass(frozen=True, slots=True)
class RenderRequest:
    """Complete rendering instructions for a chapter video."""

    chapter_id: int
    """Database ID of the chapter being rendered."""

    image_paths: list[str]
    """Storage-relative paths to the original manga page images, in order."""

    audio_path: str | None
    """Storage-relative or absolute path to the narration audio, or ``None``."""

    panel_timings: list[PanelTiming] = field(default_factory=list)
    """Per-panel timing instructions aligned with the audio track."""

    zoom_pans: list[ZoomPan] = field(default_factory=list)
    """Per-panel zoom/pan instructions; parallel to ``panel_timings``."""

    output_path: str = ""
    """Destination path for the rendered video file."""


@dataclass(frozen=True, slots=True)
class RenderResult:
    """Normalized video rendering output.

    Provider-specific response formats must never be exposed through this type.
    """

    video_path: str
    """Path to the rendered video file."""

    duration_seconds: float
    """Total duration of the rendered video in seconds."""

    provider_metadata: dict[str, object] = field(default_factory=dict)
    """Provider-neutral metadata (e.g. codec, resolution, render time).

    Keys and values must be JSON-serialisable and provider-neutral.
    """


class VideoRenderer(ABC):
    """Interface every video renderer implementation must satisfy."""

    @abstractmethod
    async def render(self, request: RenderRequest) -> RenderResult:
        """Render a chapter video from images, audio, and timing instructions.

        Args:
            request: All rendering parameters; never vendor-specific.

        Returns:
            Normalized :class:`RenderResult`; never a vendor-specific object.

        Raises:
            :exc:`~app.services.providers.base.ProviderError`:
                When the renderer cannot produce a video.
        """
