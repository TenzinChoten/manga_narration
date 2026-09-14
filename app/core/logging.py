"""Application logging configuration."""

import logging
import sys
from urllib.parse import urlparse

from app.config.settings import settings


def _redact_database_url(url: str) -> str:
    """Return a database URL with credentials removed for safe logging."""
    parsed = urlparse(url)
    host = parsed.hostname or "unknown"
    port = f":{parsed.port}" if parsed.port else ""
    database = parsed.path.lstrip("/") or "unknown"
    return f"{parsed.scheme}://***@{host}{port}/{database}"


def configure_logging() -> None:
    """Configure root logging for development and production."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
        force=True,
    )

    # [Reason] Reduce noise from third-party libraries in normal operation.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.database_echo else logging.WARNING
    )

    app_logger = logging.getLogger("app")
    app_logger.info(
        "Logging configured (level=%s, environment=%s, database=%s)",
        settings.log_level.upper(),
        settings.environment,
        _redact_database_url(settings.database_url),
    )
