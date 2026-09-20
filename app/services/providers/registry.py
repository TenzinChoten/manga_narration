"""Provider registry: register and resolve AI provider implementations.

Usage
-----
Providers are registered by name at application startup (mock providers are
pre-registered automatically).  Application code never imports a concrete
provider class directly; it calls the ``get_*`` helpers here.

To add a new provider in the future::

    from app.services.providers.registry import register_ocr_provider
    from my_vendor.ocr import MyVendorOCR

    register_ocr_provider("myvendor", MyVendorOCR())

Then set ``OCR_PROVIDER=myvendor`` in the environment.

PaddleOCR
---------
The ``"paddleocr"`` OCR provider is registered lazily at startup.
Set ``OCR_PROVIDER=paddleocr`` to use it.  PaddlePaddle is only imported
when this function is called, so tests that use the mock provider never
load the PaddlePaddle shared libraries.
"""

import logging
from typing import TypeVar

from app.services.providers.base import ProviderNotFoundError
from app.services.providers.narration.base import NarrationProvider
from app.services.providers.ocr.base import OCRProvider
from app.services.providers.tts.base import TTSProvider
from app.services.providers.video.base import VideoRenderer
from app.services.providers.vision.base import VisionProvider

logger = logging.getLogger(__name__)

T = TypeVar("T")

# ---------------------------------------------------------------------------
# Internal registries — plain dicts keyed by provider name.
# ---------------------------------------------------------------------------

_ocr_providers: dict[str, OCRProvider] = {}
_vision_providers: dict[str, VisionProvider] = {}
_narration_providers: dict[str, NarrationProvider] = {}
_tts_providers: dict[str, TTSProvider] = {}
_video_renderers: dict[str, VideoRenderer] = {}


# ---------------------------------------------------------------------------
# Registration helpers
# ---------------------------------------------------------------------------


def register_ocr_provider(name: str, provider: OCRProvider) -> None:
    """Register an :class:`OCRProvider` under ``name``."""
    _ocr_providers[name] = provider
    logger.debug("Registered OCR provider %r", name)


def register_vision_provider(name: str, provider: VisionProvider) -> None:
    """Register a :class:`VisionProvider` under ``name``."""
    _vision_providers[name] = provider
    logger.debug("Registered vision provider %r", name)


def register_narration_provider(name: str, provider: NarrationProvider) -> None:
    """Register a :class:`NarrationProvider` under ``name``."""
    _narration_providers[name] = provider
    logger.debug("Registered narration provider %r", name)


def register_tts_provider(name: str, provider: TTSProvider) -> None:
    """Register a :class:`TTSProvider` under ``name``."""
    _tts_providers[name] = provider
    logger.debug("Registered TTS provider %r", name)


def register_video_renderer(name: str, renderer: VideoRenderer) -> None:
    """Register a :class:`VideoRenderer` under ``name``."""
    _video_renderers[name] = renderer
    logger.debug("Registered video renderer %r", name)


# ---------------------------------------------------------------------------
# Resolution helpers
# ---------------------------------------------------------------------------


def _resolve(registry: dict[str, T], family: str, name: str) -> T:
    """Look up a provider by name, raising a clear error when missing."""
    try:
        return registry[name]
    except KeyError:
        raise ProviderNotFoundError(family=family, name=name) from None


def get_ocr_provider(name: str) -> OCRProvider:
    """Return the registered :class:`OCRProvider` for ``name``."""
    return _resolve(_ocr_providers, "ocr", name)


def get_vision_provider(name: str) -> VisionProvider:
    """Return the registered :class:`VisionProvider` for ``name``."""
    return _resolve(_vision_providers, "vision", name)


def get_narration_provider(name: str) -> NarrationProvider:
    """Return the registered :class:`NarrationProvider` for ``name``."""
    return _resolve(_narration_providers, "narration", name)


def get_tts_provider(name: str) -> TTSProvider:
    """Return the registered :class:`TTSProvider` for ``name``."""
    return _resolve(_tts_providers, "tts", name)


def get_video_renderer(name: str) -> VideoRenderer:
    """Return the registered :class:`VideoRenderer` for ``name``."""
    return _resolve(_video_renderers, "video", name)


# ---------------------------------------------------------------------------
# Bootstrap — register mock providers under the "mock" key.
# ---------------------------------------------------------------------------
# [Reason] Importing mocks here keeps the bootstrap self-contained and avoids
# scattering registration calls across the codebase.  Real provider
# registrations belong in app startup (app/main.py or a lifespan handler).
# ---------------------------------------------------------------------------

def _bootstrap_mock_providers() -> None:
    """Pre-register mock implementations under the ``"mock"`` key."""
    from app.services.providers.narration.mock import MockNarrationProvider
    from app.services.providers.ocr.mock import MockOCRProvider
    from app.services.providers.tts.mock import MockTTSProvider
    from app.services.providers.video.mock import MockVideoRenderer
    from app.services.providers.vision.mock import MockVisionProvider

    register_ocr_provider("mock", MockOCRProvider())
    register_vision_provider("mock", MockVisionProvider())
    register_narration_provider("mock", MockNarrationProvider())
    register_tts_provider("mock", MockTTSProvider())
    register_video_renderer("mock", MockVideoRenderer())


def _bootstrap_paddleocr_provider() -> None:
    """Register PaddleOCRProvider under the ``"paddleocr"`` key.

    The import of :mod:`paddleocr` is intentionally deferred to the body of
    this function.  This means PaddlePaddle is **not** loaded when the
    registry module is imported — tests that rely exclusively on mock
    providers incur zero PaddlePaddle startup overhead.

    If ``paddleocr`` is not installed, a warning is logged and the provider
    is silently skipped.  Attempting to resolve ``"paddleocr"`` will then
    raise :exc:`~app.services.providers.base.ProviderNotFoundError`.
    """
    try:
        from app.services.providers.ocr.paddleocr import PaddleOCRProvider  # noqa: PLC0415

        register_ocr_provider("paddleocr", PaddleOCRProvider())
    except ImportError:
        logger.warning(
            "paddleocr package is not installed — OCR_PROVIDER=paddleocr will "
            "not be available.  Install paddlepaddle and paddleocr to enable it."
        )


_bootstrap_mock_providers()
_bootstrap_paddleocr_provider()
