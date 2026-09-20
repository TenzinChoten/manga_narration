"""Environment-based application settings."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load configuration from environment variables and optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = Field(
        ...,
        description="Async PostgreSQL connection URL (postgresql+psycopg://...)",
    )
    environment: str = Field(
        default="development",
        description="Runtime environment name",
    )
    log_level: str = Field(
        default="INFO",
        description="Application log level",
    )
    database_echo: bool = Field(
        default=False,
        description="Echo SQL statements to logs (development only)",
    )
    app_name: str = Field(
        default="Manga Narrator",
        description="Application display name",
    )
    storage_root: str = Field(
        default="storage",
        description="Root directory for locally stored page images",
    )
    max_page_size_mb: int = Field(
        default=50,
        ge=1,
        description="Maximum allowed upload size per page image in megabytes",
    )
    max_zip_size_mb: int = Field(
        default=500,
        ge=1,
        description="Maximum allowed ZIP upload size in megabytes",
    )
    max_pages_per_chapter: int = Field(
        default=500,
        ge=1,
        description="Maximum number of page images allowed per chapter import",
    )
    max_zip_expansion_ratio: float = Field(
        default=100.0,
        ge=1.0,
        description="Maximum allowed uncompressed/compressed ZIP size ratio",
    )
    cors_origins: str = Field(
        default="http://localhost:3000",
        description="Comma-separated list of allowed CORS origins",
    )

    # ---------------------------------------------------------------------------
    # AI provider selection (Step 4.1+)
    # Set these environment variables to switch from mock to a real provider.
    # ---------------------------------------------------------------------------

    ocr_provider: str = Field(
        default="mock",
        description="Name of the registered OCR provider (e.g. 'mock')",
    )
    vision_provider: str = Field(
        default="mock",
        description="Name of the registered vision analysis provider (e.g. 'mock')",
    )
    narration_provider: str = Field(
        default="mock",
        description="Name of the registered narration generation provider (e.g. 'mock')",
    )
    tts_provider: str = Field(
        default="mock",
        description="Name of the registered TTS provider (e.g. 'mock')",
    )
    video_renderer: str = Field(
        default="mock",
        description="Name of the registered video renderer (e.g. 'mock')",
    )

    @property
    def is_production(self) -> bool:
        """Return True when running in production."""
        return self.environment.lower() == "production"

    @property
    def storage_root_path(self) -> Path:
        """Return the storage root as a Path object."""
        return Path(self.storage_root)

    @property
    def max_page_size_bytes(self) -> int:
        """Return the configured page size limit in bytes."""
        return self.max_page_size_mb * 1024 * 1024

    @property
    def max_zip_size_bytes(self) -> int:
        """Return the configured ZIP upload limit in bytes."""
        return self.max_zip_size_mb * 1024 * 1024

    @property
    def max_zip_uncompressed_bytes(self) -> int:
        """Return the safe total uncompressed ZIP limit in bytes."""
        return self.max_pages_per_chapter * self.max_page_size_bytes

    @property
    def cors_origins_list(self) -> list[str]:
        """Return parsed CORS origins."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


settings = Settings()
