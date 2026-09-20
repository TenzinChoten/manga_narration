"""PaddleOCR provider for local, CPU-based English OCR.

This module implements :class:`PaddleOCRProvider`, a concrete
:class:`~app.services.providers.ocr.base.OCRProvider` that runs PaddleOCR
locally using the English text-detection and recognition models.

Design notes
------------
* **Engine lifecycle** — The PaddleOCR engine is created once on the first
  call to :meth:`PaddleOCRProvider.extract_text` and reused for all subsequent
  calls.  Initialization can be expensive (model loading), so we avoid
  re-creating it per request.

* **Coordinate normalization** — PaddleOCR returns four-point polygons
  ``[[x1,y1],[x2,y2],[x3,y3],[x4,y4]]`` in pixel coordinates.  We compute the
  axis-aligned enclosing rectangle from those points and normalize to
  ``[0.0, 1.0]`` relative to the image dimensions::

      x = min(xi) / image_width
      y = min(yi) / image_height
      width  = (max(xi) - min(xi)) / image_width
      height = (max(yi) - min(yi)) / image_height

  All values are clamped to ``[0.0, 1.0]`` to guard against sub-pixel
  rounding errors.

* **Block ordering** — The ``sequence`` field reflects PaddleOCR's raw
  detection order for this step.  It is **not** the final manga dialogue
  reading order; that will be determined after panel detection is implemented.

* **Vendor isolation** — No PaddleOCR-specific objects are exposed outside
  this module.  Callers only ever see :class:`~app.services.providers.ocr.base.OCRResult`
  and :class:`~app.services.providers.ocr.base.OCRBlock`.

* **Model download** — On first initialization PaddleOCR downloads English
  model weights to ``~/.paddleocr/``.  Subsequent runs use the cached models.
  No API key or network access is required after the first download.
"""

from __future__ import annotations

import io
import logging
import tempfile
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

from app.services.providers.base import ProviderError
from app.services.providers.ocr.base import OCRBlock, OCRProvider, OCRResult

if TYPE_CHECKING:
    # Keep the PaddleOCR type hint available for type checkers without
    # importing PaddlePaddle at module load time.
    from paddleocr import PaddleOCR as _PaddleOCREngine

logger = logging.getLogger(__name__)


def _get_image_size(image_bytes: bytes) -> tuple[int, int]:
    """Return ``(width, height)`` for *image_bytes* using Pillow."""
    from PIL import Image  # Pillow is already a project dependency.

    with Image.open(io.BytesIO(image_bytes)) as img:
        return img.size  # (width, height)


def _normalize(value: float) -> float:
    """Clamp *value* to the closed interval ``[0.0, 1.0]``."""
    return max(0.0, min(1.0, value))


def _bbox_to_normalized(
    bbox: list[list[float]],
    image_width: int,
    image_height: int,
) -> tuple[float, float, float, float]:
    """Convert a four-point PaddleOCR bounding polygon to normalized coords.

    Args:
        bbox: Four ``[x, y]`` pixel-space points,
            e.g. ``[[x1,y1],[x2,y2],[x3,y3],[x4,y4]]``.
        image_width: Full pixel width of the source image.
        image_height: Full pixel height of the source image.

    Returns:
        ``(x, y, width, height)`` all in the range ``[0.0, 1.0]``.

    Note:
        We derive the axis-aligned enclosing rectangle from ``min/max`` of the
        four points so that rotated / skewed boxes are handled correctly.
    """
    xs = [pt[0] for pt in bbox]
    ys = [pt[1] for pt in bbox]
    left = min(xs)
    right = max(xs)
    top = min(ys)
    bottom = max(ys)

    w = image_width or 1
    h = image_height or 1

    x = _normalize(left / w)
    y = _normalize(top / h)
    width = _normalize((right - left) / w)
    height = _normalize((bottom - top) / h)
    return x, y, width, height


class PaddleOCRProvider(OCRProvider):
    """Local OCR provider powered by PaddleOCR (English, CPU).

    The provider requires ``paddlepaddle`` and ``paddleocr`` to be installed.
    Model files are downloaded automatically to ``~/.paddleocr/`` on first use.

    Example::

        provider = PaddleOCRProvider()
        result = await provider.extract_text(image_bytes)
        for block in result.blocks:
            print(block.sequence, block.text, block.confidence, block.x, block.y)

    Args:
        lang: PaddleOCR language code. Defaults to ``"en"`` (English).
            Keep this as English-only for V1; multilingual support is a future
            step.
        use_textline_orientation: Whether to enable text-direction classification
            (PaddleOCR 3.7+; replaces the deprecated ``use_angle_cls`` flag).
            Useful for rotated or upside-down speech bubbles.
    """

    def __init__(
        self,
        *,
        lang: str = "en",
        use_textline_orientation: bool = True,
    ) -> None:
        self._lang = lang
        self._use_textline_orientation = use_textline_orientation
        # Lazy — engine is created on first extract_text call.
        self._engine: _PaddleOCREngine | None = None

    # ------------------------------------------------------------------
    # Engine lifecycle
    # ------------------------------------------------------------------

    def _get_engine(self) -> _PaddleOCREngine:
        """Return the (possibly already-initialized) PaddleOCR engine.

        The engine is created once and reused.  This defers the model-loading
        cost to the first actual OCR call.
        """
        if self._engine is None:
            logger.info(
                "Initializing PaddleOCR engine (lang=%r, use_textline_orientation=%s). "
                "Models will be downloaded to ~/.paddleocr/ if not already cached.",
                self._lang,
                self._use_textline_orientation,
            )
            try:
                from paddleocr import PaddleOCR  # type: ignore[import-untyped]

                # PaddleOCR 3.7+: use_angle_cls and show_log were removed.
                # use_textline_orientation is the replacement for text-direction
                # classification (detects rotated/upside-down speech bubbles).
                self._engine = PaddleOCR(
                    use_textline_orientation=self._use_textline_orientation,
                    lang=self._lang,
                )
            except Exception as exc:
                raise ProviderError(
                    f"Failed to initialize PaddleOCR engine: {exc}"
                ) from exc
            logger.info("PaddleOCR engine ready.")
        return self._engine

    # ------------------------------------------------------------------
    # OCRProvider interface
    # ------------------------------------------------------------------

    async def extract_text(
        self,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
    ) -> OCRResult:
        """Extract text from *image_bytes* using PaddleOCR.

        Args:
            image_bytes: Raw image bytes (JPEG, PNG, WebP).
            mime_type: MIME type hint; used only for selecting a file suffix
                when writing the temporary file.

        Returns:
            Normalized :class:`~app.services.providers.ocr.base.OCRResult`
            with coordinates in ``[0.0, 1.0]`` and blocks ordered by
            PaddleOCR's raw detection sequence.

        Raises:
            :exc:`~app.services.providers.base.ProviderError`:
                If PaddleOCR cannot process the image or raises any exception.
        """
        logger.debug(
            "PaddleOCRProvider.extract_text — %d bytes, mime_type=%r",
            len(image_bytes),
            mime_type,
        )

        # ------------------------------------------------------------------
        # Image dimensions (needed for coordinate normalization).
        # ------------------------------------------------------------------
        try:
            image_width, image_height = _get_image_size(image_bytes)
        except Exception as exc:
            raise ProviderError(
                f"Cannot read image dimensions: {exc}"
            ) from exc

        # ------------------------------------------------------------------
        # Convert bytes to a numpy array so predict() doesn't need a file.
        # ------------------------------------------------------------------
        try:
            import numpy as np  # type: ignore[import-untyped]

            img_array = np.frombuffer(image_bytes, dtype=np.uint8)
            import cv2  # type: ignore[import-untyped]  # bundled with paddleocr

            img_decoded = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            if img_decoded is None:
                raise ValueError("cv2.imdecode returned None for the supplied bytes")
        except ProviderError:
            raise
        except Exception:
            # Fall back to a temp file if numpy/cv2 decode fails.
            img_decoded = None

        if img_decoded is not None:
            input_data = img_decoded
        else:
            # Temp-file fallback.
            suffix = _mime_to_suffix(mime_type)
            try:
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                    tmp.write(image_bytes)
                    input_data = tmp.name  # type: ignore[assignment]
            except OSError as exc:
                raise ProviderError(
                    f"Cannot write temporary image file: {exc}"
                ) from exc

        # ------------------------------------------------------------------
        # Run OCR via predict() (PaddleOCR 3.7+ API).
        # ------------------------------------------------------------------
        start = time.monotonic()
        tmp_path_to_clean: str | None = None
        if isinstance(input_data, str):
            tmp_path_to_clean = input_data
        try:
            engine = self._get_engine()
            # predict() returns a list with one result dict per input image.
            # We explicitly disable doc_orientation_classify. It incorrectly
            # detects 270-deg rotation on long vertical strips, causing the
            # 16000px height to become width, which is then crushed by the 4000px
            # max_side_limit down to 200px height, destroying all text.
            raw_results: Any = engine.predict(
                input_data,
                use_doc_orientation_classify=False
            )
        except ProviderError:
            raise  # already wrapped
        except Exception as exc:
            raise ProviderError(
                f"PaddleOCR raised an error during text extraction: {exc}"
            ) from exc
        finally:
            if tmp_path_to_clean:
                try:
                    Path(tmp_path_to_clean).unlink(missing_ok=True)
                except OSError:
                    pass  # best-effort cleanup

        elapsed = time.monotonic() - start
        logger.debug("PaddleOCR predict() completed in %.3fs.", elapsed)

        # ------------------------------------------------------------------
        # Parse result into normalized OCRBlock list.
        # ------------------------------------------------------------------
        blocks = _parse_predict_result(raw_results, image_width, image_height)

        logger.info(
            "PaddleOCRProvider: %d block(s) detected in %.3fs.",
            len(blocks),
            elapsed,
        )

        full_text = "\n".join(block.text for block in blocks)
        return OCRResult(full_text=full_text, blocks=blocks)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _mime_to_suffix(mime_type: str) -> str:
    """Map a MIME type to a file suffix for the temporary file."""
    _map = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    return _map.get(mime_type, ".jpg")


def _parse_predict_result(
    raw_results: Any,
    image_width: int,
    image_height: int,
) -> list[OCRBlock]:
    """Convert PaddleOCR 3.7 ``predict()`` output into :class:`OCRBlock` list.

    ``predict()`` returns a list with one dict-like :class:`paddlex.inference.
    pipelines.ocr.result.OCRResult` per input image.  The relevant keys are::

        {
          'rec_texts':  list[str],            # recognized text per line
          'rec_scores': list[float],          # confidence per line
          'rec_polys':  list[np.ndarray],     # shape (4, 2) int pixel coords
        }

    Args:
        raw_results: The value returned by ``engine.predict()``.
        image_width: Pixel width of the source image.
        image_height: Pixel height of the source image.

    Returns:
        List of :class:`OCRBlock` instances in PaddleOCR detection order.
        Returns an empty list for any falsy/empty result.
    """
    if not raw_results:
        return []

    # predict() always wraps results in a list; take the first (our single image).
    page = raw_results[0] if raw_results else None
    if not page:
        return []

    try:
        rec_texts: list[str] = list(page.get("rec_texts", []) or [])
        rec_scores: list[float | None] = list(page.get("rec_scores", []) or [])
        rec_polys: list[Any] = list(page.get("rec_polys", []) or [])
    except Exception:
        logger.debug("Could not extract fields from predict() result", exc_info=True)
        return []

    if not rec_texts:
        return []

    blocks: list[OCRBlock] = []
    n = len(rec_texts)

    for sequence in range(n):
        text = rec_texts[sequence] if sequence < len(rec_texts) else ""
        if not str(text).strip():
            continue  # skip whitespace-only detections

        score_raw = rec_scores[sequence] if sequence < len(rec_scores) else None
        confidence: float | None = float(score_raw) if score_raw is not None else None

        poly_raw = rec_polys[sequence] if sequence < len(rec_polys) else None
        if poly_raw is None:
            logger.debug("Missing polygon at sequence %d, skipping.", sequence)
            continue

        # Convert numpy array / nested list of 4 points to list[list[float]].
        try:
            bbox = [[float(pt[0]), float(pt[1])] for pt in poly_raw]
        except Exception:
            logger.debug(
                "Malformed polygon at sequence %d: %r", sequence, poly_raw, exc_info=True
            )
            continue

        if len(bbox) < 2:
            logger.debug("Polygon at sequence %d has fewer than 2 points.", sequence)
            continue

        x, y, width, height = _bbox_to_normalized(bbox, image_width, image_height)

        blocks.append(
            OCRBlock(
                text=str(text),
                x=x,
                y=y,
                width=width,
                height=height,
                confidence=confidence,
                sequence=sequence,
            )
        )

    return blocks


# ---------------------------------------------------------------------------
# Legacy helpers kept for unit-test mocking compatibility.
# ---------------------------------------------------------------------------


def _parse_result(
    raw_result: Any,
    image_width: int,
    image_height: int,
) -> list[OCRBlock]:
    """Convert **legacy** ``ocr()`` output into :class:`OCRBlock` list.

    .. deprecated::
        PaddleOCR 3.7 deprecated ``ocr()``; use :func:`_parse_predict_result`
        for production code.  This function is retained only so that existing
        unit tests that mock the old nested-list format continue to work.

    PaddleOCR ``ocr()`` returned::

        [
          [  # one list per input image
            [ [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ('text', score) ],
            ...
          ]
        ]
    """
    if not raw_result:
        return []

    page_data = raw_result[0] if raw_result else None
    if not page_data:
        return []

    blocks: list[OCRBlock] = []
    for sequence, entry in enumerate(page_data):
        block = _parse_entry(entry, sequence, image_width, image_height)
        if block is not None:
            blocks.append(block)

    return blocks


def _parse_entry(
    entry: Any,
    sequence: int,
    image_width: int,
    image_height: int,
) -> OCRBlock | None:
    """Parse a single legacy ``ocr()`` detection entry into an :class:`OCRBlock`.

    A valid entry looks like::

        [ [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ('recognized text', 0.97) ]

    Returns ``None`` for malformed entries so the caller can skip them.
    """
    try:
        bbox_raw, text_info = entry[0], entry[1]

        # --- text and confidence -------------------------------------------
        if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
            text: str = str(text_info[0])
            raw_conf = text_info[1]
            confidence: float | None = float(raw_conf) if raw_conf is not None else None
        else:
            text = str(text_info) if text_info else ""
            confidence = None

        if not text.strip():
            return None  # skip whitespace-only blocks

        # --- bounding box --------------------------------------------------
        if not isinstance(bbox_raw, (list, tuple)) or len(bbox_raw) < 2:
            logger.debug("Skipping malformed bbox at sequence %d: %r", sequence, bbox_raw)
            return None

        # Ensure each point has at least 2 elements.
        bbox: list[list[float]] = []
        for pt in bbox_raw:
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                bbox.append([float(pt[0]), float(pt[1])])
            else:
                logger.debug(
                    "Malformed point in bbox at sequence %d: %r", sequence, pt
                )
                return None

        x, y, width, height = _bbox_to_normalized(bbox, image_width, image_height)

        return OCRBlock(
            text=text,
            x=x,
            y=y,
            width=width,
            height=height,
            confidence=confidence,
            sequence=sequence,
        )
    except Exception:
        logger.debug(
            "Skipping unparse-able entry at sequence %d: %r",
            sequence,
            entry,
            exc_info=True,
        )
        return None
