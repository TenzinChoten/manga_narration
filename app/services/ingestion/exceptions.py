"""Chapter ingestion domain errors."""


class IngestionError(Exception):
    """Base class for ingestion failures."""


class ProjectNotFoundError(IngestionError):
    """Raised when the target project does not exist."""


class IngestionConflictError(IngestionError):
    """Raised when a chapter would violate uniqueness constraints."""


class IngestionValidationError(IngestionError):
    """Raised when uploaded chapter data fails validation."""
