"""Application configuration helpers."""

from __future__ import annotations

from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Typed container for database connection settings."""

    db_name: str
    db_user: str
    db_password: str
    db_host: str
    db_port: int


def load_settings() -> Settings:
    """Load settings from environment variables and return a typed object."""

    # Load variables from a local .env file when it exists.
    # This keeps the project easy to run both locally and in Docker.
    load_dotenv()

    return Settings(
        db_name=getenv("POSTGRES_DB", "student_rooms"),
        db_user=getenv("POSTGRES_USER", "student_rooms_user"),
        db_password=getenv("POSTGRES_PASSWORD", "student_rooms_password"),
        db_host=getenv("POSTGRES_HOST", "localhost"),
        db_port=int(getenv("POSTGRES_PORT", "5432")),
    )
