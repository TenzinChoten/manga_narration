"""Unit tests for deterministic page ordering."""

import pytest

from app.services.ingestion.exceptions import IngestionValidationError
from app.services.ingestion.page_ordering import extract_page_number, order_uploads
from tests.helpers import make_test_image


def test_numeric_filename_ordering() -> None:
    """001..010 style filenames map to page numbers 1..10 in order."""
    uploads = [
        ("010.jpg", b"a"),
        ("002.jpg", b"b"),
        ("001.jpg", b"c"),
    ]
    ordered = order_uploads(uploads)

    assert [item.page_number for item in ordered] == [1, 2, 10]


def test_page_prefix_filename_ordering() -> None:
    """page_001 style filenames are ordered deterministically."""
    uploads = [
        ("page_003.jpg", b"c"),
        ("page_001.jpg", b"a"),
        ("page_002.jpg", b"b"),
    ]
    ordered = order_uploads(uploads)

    assert [item.page_number for item in ordered] == [1, 2, 3]


def test_image_prefix_filename_ordering() -> None:
    """image_016.webp style filenames are ordered lowest to highest."""
    uploads = [
        ("image_016.webp", b"d"),
        ("image_002.webp", b"b"),
        ("image_001.webp", b"a"),
    ]
    ordered = order_uploads(uploads)

    assert [item.page_number for item in ordered] == [1, 2, 16]
    assert extract_page_number("image_016.webp") == 16


def test_uses_last_number_in_filename() -> None:
    """The last numeric group in a filename determines page order."""
    uploads = [
        ("chapter01_page010.jpg", b"c"),
        ("chapter01_page002.jpg", b"b"),
        ("chapter01_page001.jpg", b"a"),
    ]
    ordered = order_uploads(uploads)

    assert [item.page_number for item in ordered] == [1, 2, 10]


def test_duplicate_page_numbers_rejected() -> None:
    """Duplicate derived page numbers fail validation."""
    with pytest.raises(IngestionValidationError, match="Duplicate page number"):
        order_uploads([("001.jpg", b"a"), ("001.png", b"b")])


def test_ambiguous_filename_rejected() -> None:
    """Filenames without extractable page numbers are rejected."""
    with pytest.raises(IngestionValidationError, match="Cannot determine page order"):
        order_uploads([("cover.jpg", make_test_image())])


def test_path_traversal_filename_rejected() -> None:
    """Unsafe filenames with traversal characters are rejected."""
    with pytest.raises(IngestionValidationError, match="unsafe path"):
        extract_page_number("../../001.jpg")
