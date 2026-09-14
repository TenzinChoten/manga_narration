"""Shared helpers for ingestion tests."""

import io

from PIL import Image


def make_test_image(
    width: int = 100,
    height: int = 150,
    image_format: str = "JPEG",
    color: str = "white",
) -> bytes:
    """Create in-memory image bytes for upload tests."""
    image = Image.new("RGB", (width, height), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()
