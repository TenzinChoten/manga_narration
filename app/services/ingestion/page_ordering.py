"""Deterministic page ordering from uploaded filenames."""

import re
from dataclasses import dataclass
from pathlib import Path

from app.services.ingestion.exceptions import IngestionValidationError

SUPPORTED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


@dataclass(frozen=True, slots=True)
class OrderedUpload:
    """An upload mapped to a deterministic page number."""

    original_filename: str
    page_number: int
    content: bytes


def validate_upload_filename(filename: str | None) -> str:
    """Reject empty, hidden, or path-traversal filenames."""
    if filename is None or not filename.strip():
        raise IngestionValidationError("Uploaded files must have non-empty filenames")

    basename = Path(filename).name
    if not basename or basename.startswith("."):
        raise IngestionValidationError(f"Invalid filename: {filename!r}")

    if ".." in filename or "/" in filename or "\\" in filename or "\x00" in filename:
        raise IngestionValidationError(
            f"Filename contains unsafe path characters: {filename!r}"
        )

    return basename


def extract_page_number(filename: str) -> int:
    """Extract the trailing number from a filename for page ordering."""
    safe_name = validate_upload_filename(filename)
    extension = Path(safe_name).suffix.lower().lstrip(".")

    if extension not in SUPPORTED_EXTENSIONS:
        raise IngestionValidationError(
            f"Unsupported file type: {safe_name!r}"
        )

    digit_groups = re.findall(r"\d+", Path(safe_name).stem)
    if not digit_groups:
        raise IngestionValidationError(
            f"Cannot determine page order from filename: {safe_name!r}"
        )

    # [Reason] Use the last number so names like image_016.webp map to page 16.
    page_number = int(digit_groups[-1])
    if page_number < 1:
        raise IngestionValidationError(
            f"Page numbers must be positive integers: {safe_name!r}"
        )

    return page_number


def order_uploads(uploads: list[tuple[str, bytes]]) -> list[OrderedUpload]:
    """Return uploads sorted lowest page number to highest."""
    if not uploads:
        raise IngestionValidationError("At least one page image is required")

    ordered: list[OrderedUpload] = []
    seen_numbers: set[int] = set()

    for filename, content in uploads:
        page_number = extract_page_number(filename)
        if page_number in seen_numbers:
            raise IngestionValidationError(
                f"Duplicate page number {page_number} derived from filenames"
            )
        seen_numbers.add(page_number)
        ordered.append(
            OrderedUpload(
                original_filename=validate_upload_filename(filename),
                page_number=page_number,
                content=content,
            )
        )

    ordered.sort(key=lambda item: item.page_number)
    return ordered
