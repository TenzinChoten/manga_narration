"""Safe ZIP archive extraction for chapter page images."""

import io
import zipfile
from pathlib import PurePosixPath

from app.services.ingestion.exceptions import IngestionValidationError

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class ZipExtractionError(IngestionValidationError):
    """Raised when a ZIP archive fails validation or extraction."""


def extract_image_uploads(
    zip_bytes: bytes,
    *,
    max_archive_bytes: int,
    max_uncompressed_bytes: int,
    max_files: int,
    max_expansion_ratio: float,
    max_member_bytes: int,
) -> list[tuple[str, bytes]]:
    """Extract supported image files from a ZIP archive into memory."""
    if not zip_bytes:
        raise ZipExtractionError("ZIP archive is empty")

    if len(zip_bytes) > max_archive_bytes:
        raise ZipExtractionError("ZIP archive exceeds maximum allowed size")

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
            corrupt_member = archive.testzip()
            if corrupt_member is not None:
                raise ZipExtractionError("Corrupt ZIP archive")

            image_members: list[tuple[zipfile.ZipInfo, str]] = []
            total_uncompressed = 0

            for info in archive.infolist():
                if info.is_dir():
                    continue

                safe_name = _safe_member_name(info.filename)
                if safe_name is None:
                    continue

                if info.file_size > max_member_bytes:
                    raise ZipExtractionError(
                        f"File {safe_name} exceeds maximum allowed image size"
                    )

                total_uncompressed += info.file_size
                if total_uncompressed > max_uncompressed_bytes:
                    raise ZipExtractionError("ZIP archive exceeds safe uncompressed size")

                image_members.append((info, safe_name))

            if not image_members:
                raise ZipExtractionError(
                    "ZIP does not contain any supported image files"
                )

            if len(image_members) > max_files:
                raise ZipExtractionError(
                    f"ZIP contains too many images (max {max_files})"
                )

            expansion_ratio = total_uncompressed / len(zip_bytes)
            if expansion_ratio > max_expansion_ratio:
                raise ZipExtractionError("ZIP archive exceeds safe expansion ratio")

            uploads: list[tuple[str, bytes]] = []
            for info, safe_name in image_members:
                # [Reason] Read by ZipInfo to avoid trusting archive path strings.
                uploads.append((safe_name, archive.read(info)))

            return uploads
    except zipfile.BadZipFile as exc:
        raise ZipExtractionError("Corrupt ZIP archive") from exc


def _safe_member_name(filename: str) -> str | None:
    """Return a basename for supported image entries or None to skip."""
    normalized = filename.replace("\\", "/")
    if normalized.startswith("/") or ".." in PurePosixPath(normalized).parts:
        raise ZipExtractionError("ZIP archive contains unsafe paths")

    parts = PurePosixPath(normalized).parts
    if not parts:
        return None

    if parts[0] == "__MACOSX" or any(part == ".DS_Store" for part in parts):
        return None

    basename = PurePosixPath(normalized).name
    if not basename or basename.startswith("."):
        return None

    extension = PurePosixPath(basename).suffix.lower()
    if extension not in IMAGE_EXTENSIONS:
        return None

    return basename
