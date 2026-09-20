"""Integration test for PaddleOCRProvider against a real manga image.

This test is marked ``integration`` and is **excluded from the normal test
suite**.  Run it only when you want to validate real OCR output:

    # Use the bundled test image (storage/projects/3/chapters/2/pages/004.webp):
    pytest tests/test_paddleocr_integration.py -m integration -v -s

    # Use a custom image path:
    OCR_TEST_IMAGE=/path/to/page.jpg pytest tests/test_paddleocr_integration.py -m integration -v -s

Requirements
------------
* ``paddlepaddle`` and ``paddleocr`` must be installed.
* Models will be downloaded to ``~/.paddleocr/`` on first run.
* No API key or internet access is required after the initial model download.

What this test prints
---------------------
For each detected text block:

    [SEQ=0] conf=0.9512 | x=0.041 y=0.083 w=0.321 h=0.045 | "Hello world"

This is intentionally verbose so you can visually inspect OCR quality before
deciding what to persist to the database.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Skip the entire module if paddleocr is not installed.
# ---------------------------------------------------------------------------
paddleocr = pytest.importorskip(
    "paddleocr",
    reason="paddleocr not installed — run: pip install paddlepaddle paddleocr",
)

from app.services.providers.ocr.base import OCRResult  # noqa: E402
from app.services.providers.ocr.paddleocr import PaddleOCRProvider  # noqa: E402

# ---------------------------------------------------------------------------
# Locate test image
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).parent.parent

# Smallest real WebP stored in the project (≈47 KB, fast to OCR).
_DEFAULT_TEST_IMAGE = (
    _REPO_ROOT / "storage" / "projects" / "3" / "chapters" / "2" / "pages" / "004.webp"
)


def _get_test_image_path() -> Path:
    """Return the image path to test against.

    Reads ``OCR_TEST_IMAGE`` env var; falls back to the bundled 004.webp.
    """
    env_path = os.environ.get("OCR_TEST_IMAGE")
    if env_path:
        p = Path(env_path)
        if not p.is_file():
            pytest.skip(f"OCR_TEST_IMAGE={env_path!r} does not exist — skipping.")
        return p

    if not _DEFAULT_TEST_IMAGE.is_file():
        pytest.skip(
            f"Default test image not found at {_DEFAULT_TEST_IMAGE}. "
            "Set OCR_TEST_IMAGE=/path/to/image.jpg to supply one."
        )
    return _DEFAULT_TEST_IMAGE


# ---------------------------------------------------------------------------
# Integration test
# ---------------------------------------------------------------------------


@pytest.mark.integration
def test_paddleocr_real_image(capsys: pytest.CaptureFixture[str]) -> None:
    """Run real OCR against a manga page and print detected blocks.

    This test does NOT assert on specific text content — OCR output depends on
    the input image.  Its purpose is to let you visually inspect quality.

    The only structural assertion is that the result is a valid OCRResult.
    """
    import asyncio
    from PIL import Image

    image_path = _get_test_image_path()
    image_bytes = image_path.read_bytes()
    mime_type = _path_to_mime(image_path)
    
    with Image.open(image_path) as img:
        img_width, img_height = img.size
        img_format = img.format

    print(f"\n{'='*60}")
    print("Image:")
    print(f"  path: {image_path}")
    print(f"  width: {img_width}")
    print(f"  height: {img_height}")
    print(f"  format: {img_format}")
    print(f"  size: {len(image_bytes):,} bytes")
    print(f"  MIME: {mime_type}")
    print("="*60)

    import time
    start_time = time.monotonic()
    
    provider = PaddleOCRProvider()
    result: OCRResult = asyncio.run(
        provider.extract_text(image_bytes, mime_type=mime_type)
    )
    
    elapsed = time.monotonic() - start_time

    # ------------------------------------------------------------------
    # Print results for visual inspection.
    # ------------------------------------------------------------------
    print(f"\nOCR blocks ({len(result.blocks)} detected in {elapsed:.2f}s):\n")

    if not result.blocks:
        print("  (no text detected)")
    else:
        for block in result.blocks:
            conf_str = f"{block.confidence:.4f}" if block.confidence is not None else "None"
            print(f"  [{block.sequence}]")
            print(f'  text: "{block.text}"')
            print(f"  confidence: {conf_str}")
            print(f"  normalized_box:")
            print(f"    x: {block.x:.4f}")
            print(f"    y: {block.y:.4f}")
            print(f"    width: {block.width:.4f}")
            print(f"    height: {block.height:.4f}")
            print()

    print(f"full_text ({len(result.full_text)} chars):\n{'-'*40}")
    print(result.full_text or "(empty)")
    print("="*60)

    # ------------------------------------------------------------------
    # Structural assertions only.
    # ------------------------------------------------------------------
    assert isinstance(result, OCRResult)
    assert isinstance(result.blocks, list)
    for block in result.blocks:
        assert 0.0 <= block.x <= 1.0
        assert 0.0 <= block.y <= 1.0
        assert 0.0 <= block.width <= 1.0
        assert 0.0 <= block.height <= 1.0
        assert isinstance(block.sequence, int)
        assert block.sequence >= 0
        if block.confidence is not None:
            assert 0.0 <= block.confidence <= 1.0


def _path_to_mime(path: Path) -> str:
    """Infer MIME type from file extension."""
    _map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    return _map.get(path.suffix.lower(), "image/jpeg")
