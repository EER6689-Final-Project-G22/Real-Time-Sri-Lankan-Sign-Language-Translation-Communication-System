"""Settings, read from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./signbridge.db")
    # Hosting services give "postgres://..." or "postgresql://..."; SQLAlchemy
    # needs to be told which driver to use.
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str
    admin_api_key: str | None
    storage_dir: Path
    public_base_url: str | None


def get_settings() -> Settings:
    base = os.getenv("PUBLIC_BASE_URL")
    return Settings(
        database_url=_database_url(),
        admin_api_key=os.getenv("ADMIN_API_KEY") or None,
        storage_dir=Path(os.getenv("STORAGE_DIR", "./storage")),
        public_base_url=base.rstrip("/") if base else None,
    )
