"""Image validation and metadata extraction."""

import io
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError

from app.services.ingestion.exceptions import IngestionValidationError

SUPPORTED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_TO_EXTENSION = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


@dataclass(frozen=True, slots=True)
class ImageMetadata:
    """Validated image properties extracted during ingestion."""

    width: int
    height: int
    format: str
    extension: str


def validate_image(content: bytes, max_size_bytes: int) -> ImageMetadata:
    """Validate image bytes and return dimensions plus normalized format."""
    if not content:
        raise IngestionValidationError("Image file is empty")

    if len(content) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        raise IngestionValidationError(
            f"Image exceeds maximum allowed size of {max_mb:.0f} MB"
        )

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise IngestionValidationError("Invalid or corrupt image file") from exc

    try:
        with Image.open(io.BytesIO(content)) as image:
            image_format = (image.format or "").upper()
            if image_format not in SUPPORTED_PIL_FORMATS:
                raise IngestionValidationError(
                    f"Unsupported image format: {image_format or 'unknown'}"
                )

            width, height = image.size
            if width <= 0 or height <= 0:
                raise IngestionValidationError("Image dimensions are invalid")

            return ImageMetadata(
                width=width,
                height=height,
                format=image_format,
                extension=FORMAT_TO_EXTENSION[image_format],
            )
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise IngestionValidationError("Invalid or corrupt image file") from exc
