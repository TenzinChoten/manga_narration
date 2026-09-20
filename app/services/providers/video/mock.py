"""Mock video renderer for testing and development."""

import logging

from app.services.providers.video.base import (
    RenderRequest,
    RenderResult,
    VideoRenderer,
)

logger = logging.getLogger(__name__)


class MockVideoRenderer(VideoRenderer):
    """Deterministic video renderer used for tests and local development.

    Returns fixed, pre-defined results without invoking FFmpeg or any external
    service.
    """

    async def render(self, request: RenderRequest) -> RenderResult:
        """Return a fixed :class:`RenderResult` regardless of render inputs."""
        logger.debug(
            "MockVideoRenderer.render called (chapter_id=%d, images=%d)",
            request.chapter_id,
            len(request.image_paths),
        )
        mock_output = request.output_path or f"mock_render_chapter_{request.chapter_id}.mp4"
        total_duration = sum(
            t.end_seconds - t.start_seconds for t in request.panel_timings
        ) or 10.0
        return RenderResult(
            video_path=mock_output,
            duration_seconds=total_duration,
            provider_metadata={
                "provider": "mock",
                "codec": "none",
                "panels": len(request.panel_timings),
            },
        )
