"""Tests for the AI provider abstraction layer (Step 4.1).

Covers:
- Every provider interface can be implemented (ABC contract).
- Mock providers satisfy the interfaces (isinstance checks).
- Mock providers return the expected normalized result types.
- Result fields have the correct types and value ranges.
- Provider registry resolution works for all five families.
- Registering and resolving a custom provider name works.
- Unknown provider names raise ProviderNotFoundError.
- No external API calls are made (mocks are in-process only).
- Existing behaviour is not affected.
"""

import pytest

from app.services.providers.base import ProviderError, ProviderNotFoundError
from app.services.providers.narration.base import (
    NarrationContext,
    NarrationProvider,
    NarrationResult,
)
from app.services.providers.narration.mock import MockNarrationProvider
from app.services.providers.ocr.base import OCRBlock, OCRProvider, OCRResult
from app.services.providers.ocr.mock import MockOCRProvider
from app.services.providers.tts.base import TTSProvider, TTSRequest, TTSResult
from app.services.providers.tts.mock import MockTTSProvider
from app.services.providers.video.base import (
    PanelTiming,
    RenderRequest,
    RenderResult,
    VideoRenderer,
    ZoomPan,
)
from app.services.providers.video.mock import MockVideoRenderer
from app.services.providers.vision.base import (
    VisionProvider,
    VisionRequest,
    VisionResult,
)
from app.services.providers.vision.mock import MockVisionProvider

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FAKE_IMAGE = b"\xff\xd8\xff" + b"\x00" * 64  # not a real JPEG, but fine for mocks


# ---------------------------------------------------------------------------
# ProviderError hierarchy
# ---------------------------------------------------------------------------


def test_provider_not_found_error_is_provider_error() -> None:
    """ProviderNotFoundError is a subclass of ProviderError."""
    err = ProviderNotFoundError(family="ocr", name="nonexistent")
    assert isinstance(err, ProviderError)
    assert err.family == "ocr"
    assert err.name == "nonexistent"
    assert "ocr" in str(err)
    assert "nonexistent" in str(err)


# ---------------------------------------------------------------------------
# OCR provider
# ---------------------------------------------------------------------------


def test_mock_ocr_provider_is_ocr_provider() -> None:
    """MockOCRProvider satisfies the OCRProvider interface."""
    provider = MockOCRProvider()
    assert isinstance(provider, OCRProvider)


@pytest.mark.asyncio
async def test_mock_ocr_returns_ocr_result() -> None:
    """MockOCRProvider.extract_text returns an OCRResult."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE)
    assert isinstance(result, OCRResult)


@pytest.mark.asyncio
async def test_mock_ocr_full_text_is_non_empty() -> None:
    """OCRResult.full_text contains text."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE)
    assert result.full_text


@pytest.mark.asyncio
async def test_mock_ocr_blocks_are_ocr_block_instances() -> None:
    """OCRResult.blocks contains OCRBlock instances."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE)
    assert len(result.blocks) > 0
    for block in result.blocks:
        assert isinstance(block, OCRBlock)


@pytest.mark.asyncio
async def test_mock_ocr_block_coordinates_are_normalized() -> None:
    """OCRBlock coordinates are floats within [0.0, 1.0]."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE)
    for block in result.blocks:
        for coord in (block.x, block.y, block.width, block.height):
            assert isinstance(coord, float), f"{coord!r} is not a float"
            assert 0.0 <= coord <= 1.0, f"coordinate {coord} out of normalized range"


@pytest.mark.asyncio
async def test_mock_ocr_block_confidence_is_valid() -> None:
    """OCRBlock.confidence is None or a float in [0.0, 1.0]."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE)
    for block in result.blocks:
        if block.confidence is not None:
            assert 0.0 <= block.confidence <= 1.0


@pytest.mark.asyncio
async def test_mock_ocr_block_sequence_is_int() -> None:
    """OCRBlock.sequence values are non-negative integers."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE)
    for block in result.blocks:
        assert isinstance(block.sequence, int)
        assert block.sequence >= 0


@pytest.mark.asyncio
async def test_mock_ocr_accepts_mime_type_kwarg() -> None:
    """extract_text accepts the mime_type keyword argument."""
    provider = MockOCRProvider()
    result = await provider.extract_text(_FAKE_IMAGE, mime_type="image/png")
    assert isinstance(result, OCRResult)


# ---------------------------------------------------------------------------
# Vision provider
# ---------------------------------------------------------------------------


def test_mock_vision_provider_is_vision_provider() -> None:
    """MockVisionProvider satisfies the VisionProvider interface."""
    provider = MockVisionProvider()
    assert isinstance(provider, VisionProvider)


@pytest.mark.asyncio
async def test_mock_vision_returns_vision_result() -> None:
    """MockVisionProvider.analyze_page returns a VisionResult."""
    provider = MockVisionProvider()
    request = VisionRequest(image_bytes=_FAKE_IMAGE, mime_type="image/jpeg", page_number=1)
    result = await provider.analyze_page(request)
    assert isinstance(result, VisionResult)


@pytest.mark.asyncio
async def test_mock_vision_result_has_panels() -> None:
    """VisionResult.panels is a non-empty list."""
    provider = MockVisionProvider()
    request = VisionRequest(image_bytes=_FAKE_IMAGE, mime_type="image/jpeg", page_number=1)
    result = await provider.analyze_page(request)
    assert len(result.panels) > 0


@pytest.mark.asyncio
async def test_mock_vision_panel_coordinates_are_normalized() -> None:
    """PanelRegion coordinates are floats within [0.0, 1.0]."""
    provider = MockVisionProvider()
    request = VisionRequest(image_bytes=_FAKE_IMAGE, mime_type="image/jpeg", page_number=1)
    result = await provider.analyze_page(request)
    for panel in result.panels:
        for coord in (panel.x, panel.y, panel.width, panel.height):
            assert isinstance(coord, float), f"{coord!r} is not a float"
            assert 0.0 <= coord <= 1.0, f"coordinate {coord} out of normalized range"


@pytest.mark.asyncio
async def test_mock_vision_result_characters_and_actions() -> None:
    """VisionResult.characters and .actions are lists of strings."""
    provider = MockVisionProvider()
    request = VisionRequest(image_bytes=_FAKE_IMAGE, mime_type="image/jpeg", page_number=2)
    result = await provider.analyze_page(request)
    assert isinstance(result.characters, list)
    assert isinstance(result.actions, list)
    assert all(isinstance(c, str) for c in result.characters)
    assert all(isinstance(a, str) for a in result.actions)


# ---------------------------------------------------------------------------
# Narration provider
# ---------------------------------------------------------------------------


def test_mock_narration_provider_is_narration_provider() -> None:
    """MockNarrationProvider satisfies the NarrationProvider interface."""
    provider = MockNarrationProvider()
    assert isinstance(provider, NarrationProvider)


@pytest.mark.asyncio
async def test_mock_narration_returns_narration_result() -> None:
    """MockNarrationProvider.generate_narration returns a NarrationResult."""
    provider = MockNarrationProvider()
    context = NarrationContext(
        panel_descriptions=["Panel 1: hero stands tall"],
        dialogues=["Hello!", "Goodbye!"],
        characters=["Hero"],
        chapter_title="Chapter One",
        tone="dramatic",
    )
    result = await provider.generate_narration(context)
    assert isinstance(result, NarrationResult)


@pytest.mark.asyncio
async def test_mock_narration_result_has_text_and_scene_count() -> None:
    """NarrationResult has non-empty text and positive scene_count."""
    provider = MockNarrationProvider()
    context = NarrationContext(panel_descriptions=["desc"], dialogues=[])
    result = await provider.generate_narration(context)
    assert result.text
    assert result.scene_count > 0


@pytest.mark.asyncio
async def test_mock_narration_result_metadata_is_dict() -> None:
    """NarrationResult.metadata is a dict."""
    provider = MockNarrationProvider()
    context = NarrationContext(panel_descriptions=["desc"], dialogues=[])
    result = await provider.generate_narration(context)
    assert isinstance(result.metadata, dict)


# ---------------------------------------------------------------------------
# TTS provider
# ---------------------------------------------------------------------------


def test_mock_tts_provider_is_tts_provider() -> None:
    """MockTTSProvider satisfies the TTSProvider interface."""
    provider = MockTTSProvider()
    assert isinstance(provider, TTSProvider)


@pytest.mark.asyncio
async def test_mock_tts_returns_tts_result() -> None:
    """MockTTSProvider.synthesize returns a TTSResult."""
    provider = MockTTSProvider()
    request = TTSRequest(text="Hello world", voice_id=None, speed=1.0)
    result = await provider.synthesize(request)
    assert isinstance(result, TTSResult)


@pytest.mark.asyncio
async def test_mock_tts_result_has_audio_bytes() -> None:
    """MockTTSProvider returns non-empty audio_bytes."""
    provider = MockTTSProvider()
    request = TTSRequest(text="Narration text")
    result = await provider.synthesize(request)
    assert result.audio_bytes is not None
    assert len(result.audio_bytes) > 0


@pytest.mark.asyncio
async def test_mock_tts_result_duration_is_positive() -> None:
    """TTSResult.duration_seconds is a positive float."""
    provider = MockTTSProvider()
    request = TTSRequest(text="Some text")
    result = await provider.synthesize(request)
    assert result.duration_seconds is not None
    assert result.duration_seconds > 0.0


@pytest.mark.asyncio
async def test_mock_tts_result_metadata_is_dict() -> None:
    """TTSResult.provider_metadata is a dict."""
    provider = MockTTSProvider()
    request = TTSRequest(text="x")
    result = await provider.synthesize(request)
    assert isinstance(result.provider_metadata, dict)


# ---------------------------------------------------------------------------
# Video renderer
# ---------------------------------------------------------------------------


def test_mock_video_renderer_is_video_renderer() -> None:
    """MockVideoRenderer satisfies the VideoRenderer interface."""
    renderer = MockVideoRenderer()
    assert isinstance(renderer, VideoRenderer)


@pytest.mark.asyncio
async def test_mock_video_renderer_returns_render_result() -> None:
    """MockVideoRenderer.render returns a RenderResult."""
    renderer = MockVideoRenderer()
    request = RenderRequest(
        chapter_id=1,
        image_paths=["path/to/001.jpg", "path/to/002.jpg"],
        audio_path="path/to/audio.mp3",
        panel_timings=[
            PanelTiming(panel_number=0, start_seconds=0.0, end_seconds=5.0),
            PanelTiming(panel_number=1, start_seconds=5.0, end_seconds=10.0),
        ],
        zoom_pans=[
            ZoomPan(x=0.5, y=0.5, scale=1.0),
            ZoomPan(x=0.5, y=0.5, scale=1.2),
        ],
        output_path="renders/chapter_1.mp4",
    )
    result = await renderer.render(request)
    assert isinstance(result, RenderResult)


@pytest.mark.asyncio
async def test_mock_video_renderer_duration_matches_timings() -> None:
    """RenderResult.duration_seconds sums panel end - start times."""
    renderer = MockVideoRenderer()
    request = RenderRequest(
        chapter_id=2,
        image_paths=["img.jpg"],
        audio_path=None,
        panel_timings=[
            PanelTiming(panel_number=0, start_seconds=0.0, end_seconds=3.0),
            PanelTiming(panel_number=1, start_seconds=3.0, end_seconds=7.0),
        ],
        output_path="out.mp4",
    )
    result = await renderer.render(request)
    assert result.duration_seconds == pytest.approx(7.0)


@pytest.mark.asyncio
async def test_mock_video_renderer_default_duration_when_no_timings() -> None:
    """RenderResult.duration_seconds defaults to 10.0 when no panel timings given."""
    renderer = MockVideoRenderer()
    request = RenderRequest(chapter_id=3, image_paths=[], audio_path=None, output_path="out.mp4")
    result = await renderer.render(request)
    assert result.duration_seconds == pytest.approx(10.0)


@pytest.mark.asyncio
async def test_mock_video_renderer_uses_output_path() -> None:
    """RenderResult.video_path matches the requested output path."""
    renderer = MockVideoRenderer()
    request = RenderRequest(
        chapter_id=4,
        image_paths=[],
        audio_path=None,
        output_path="renders/my_video.mp4",
    )
    result = await renderer.render(request)
    assert result.video_path == "renders/my_video.mp4"


@pytest.mark.asyncio
async def test_mock_video_renderer_auto_output_path_when_empty() -> None:
    """RenderResult.video_path is auto-generated when output_path is empty."""
    renderer = MockVideoRenderer()
    request = RenderRequest(chapter_id=5, image_paths=[], audio_path=None, output_path="")
    result = await renderer.render(request)
    assert "5" in result.video_path  # chapter_id embedded in path


# ---------------------------------------------------------------------------
# Provider registry
# ---------------------------------------------------------------------------


def test_registry_resolves_mock_ocr_by_default() -> None:
    """Registry resolves 'mock' OCR provider."""
    from app.services.providers import registry

    provider = registry.get_ocr_provider("mock")
    assert isinstance(provider, OCRProvider)


def test_registry_resolves_mock_vision_by_default() -> None:
    """Registry resolves 'mock' vision provider."""
    from app.services.providers import registry

    provider = registry.get_vision_provider("mock")
    assert isinstance(provider, VisionProvider)


def test_registry_resolves_mock_narration_by_default() -> None:
    """Registry resolves 'mock' narration provider."""
    from app.services.providers import registry

    provider = registry.get_narration_provider("mock")
    assert isinstance(provider, NarrationProvider)


def test_registry_resolves_mock_tts_by_default() -> None:
    """Registry resolves 'mock' TTS provider."""
    from app.services.providers import registry

    provider = registry.get_tts_provider("mock")
    assert isinstance(provider, TTSProvider)


def test_registry_resolves_mock_video_renderer_by_default() -> None:
    """Registry resolves 'mock' video renderer."""
    from app.services.providers import registry

    renderer = registry.get_video_renderer("mock")
    assert isinstance(renderer, VideoRenderer)


def test_registry_raises_for_unknown_provider() -> None:
    """Registry raises ProviderNotFoundError for an unregistered name."""
    from app.services.providers import registry

    with pytest.raises(ProviderNotFoundError) as exc_info:
        registry.get_ocr_provider("nonexistent_vendor_xyz")

    assert exc_info.value.family == "ocr"
    assert exc_info.value.name == "nonexistent_vendor_xyz"


def test_registry_custom_registration_and_resolution() -> None:
    """A custom provider registered under a new name can be resolved."""
    from app.services.providers import registry

    class _CustomOCR(OCRProvider):
        async def extract_text(self, image_bytes: bytes, *, mime_type: str = "image/jpeg") -> OCRResult:
            return OCRResult(full_text="custom", blocks=[])

    registry.register_ocr_provider("custom_test_provider", _CustomOCR())
    provider = registry.get_ocr_provider("custom_test_provider")
    assert isinstance(provider, OCRProvider)
    assert isinstance(provider, _CustomOCR)


# ---------------------------------------------------------------------------
# Dependency injection functions
# ---------------------------------------------------------------------------


def test_dependency_get_ocr_provider_returns_ocr_provider() -> None:
    """get_ocr_provider() FastAPI dependency resolves an OCRProvider."""
    from app.services.dependencies import get_ocr_provider

    provider = get_ocr_provider()
    assert isinstance(provider, OCRProvider)


def test_dependency_get_vision_provider_returns_vision_provider() -> None:
    """get_vision_provider() FastAPI dependency resolves a VisionProvider."""
    from app.services.dependencies import get_vision_provider

    provider = get_vision_provider()
    assert isinstance(provider, VisionProvider)


def test_dependency_get_narration_provider_returns_narration_provider() -> None:
    """get_narration_provider() FastAPI dependency resolves a NarrationProvider."""
    from app.services.dependencies import get_narration_provider

    provider = get_narration_provider()
    assert isinstance(provider, NarrationProvider)


def test_dependency_get_tts_provider_returns_tts_provider() -> None:
    """get_tts_provider() FastAPI dependency resolves a TTSProvider."""
    from app.services.dependencies import get_tts_provider

    provider = get_tts_provider()
    assert isinstance(provider, TTSProvider)


def test_dependency_get_video_renderer_returns_video_renderer() -> None:
    """get_video_renderer() FastAPI dependency resolves a VideoRenderer."""
    from app.services.dependencies import get_video_renderer

    renderer = get_video_renderer()
    assert isinstance(renderer, VideoRenderer)


# ---------------------------------------------------------------------------
# Vendor isolation — ensure no vendor-specific packages are imported
# ---------------------------------------------------------------------------


def test_no_openai_in_providers() -> None:
    """The providers package must not import the openai module."""
    import sys

    # Trigger full import of the providers package.
    import app.services.providers  # noqa: F401

    assert "openai" not in sys.modules, "openai was unexpectedly imported"


def test_no_anthropic_in_providers() -> None:
    """The providers package must not import the anthropic module."""
    import sys

    import app.services.providers  # noqa: F401

    assert "anthropic" not in sys.modules


def test_no_google_generativeai_in_providers() -> None:
    """The providers package must not import google.generativeai."""
    import sys

    import app.services.providers  # noqa: F401

    assert "google.generativeai" not in sys.modules


def test_no_tesseract_in_providers() -> None:
    """The providers package must not import pytesseract."""
    import sys

    import app.services.providers  # noqa: F401

    assert "pytesseract" not in sys.modules


def test_no_elevenlabs_in_providers() -> None:
    """The providers package must not import elevenlabs."""
    import sys

    import app.services.providers  # noqa: F401

    assert "elevenlabs" not in sys.modules
