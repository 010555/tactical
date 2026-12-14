"""Application configuration loaded from validated environment settings."""

from __future__ import annotations

import os
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve relative paths against the backend project root rather than the
# process working directory. This keeps local commands deterministic when they
# are started from the repository root or from backend/.
BACKEND_ROOT = Path(__file__).resolve().parents[1]

TACTICAL_ENV_PREFIX = "TACTICAL_"
SUPPORTED_TACTICAL_ENV_VARS = frozenset(
    {
        "TACTICAL_ENVIRONMENT",
        "TACTICAL_DATABASE_PATH",
        "TACTICAL_SQLITE_BUSY_TIMEOUT_MS",
        "TACTICAL_LOG_LEVEL",
    }
)


class Environment(StrEnum):
    """Supported runtime environments."""

    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class LogLevel(StrEnum):
    """Supported application log levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    """Validated application settings.

    Environment variables use the ``TACTICAL_`` prefix. The optional ``.env``
    file is read from the backend project root, not from the current working
    directory.
    """

    model_config = SettingsConfigDict(
        env_prefix="TACTICAL_",
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    environment: Environment = Environment.DEVELOPMENT
    database_path: Path = Path("var/tactical.db")
    sqlite_busy_timeout_ms: int = Field(default=5000, ge=1, le=60000)
    log_level: LogLevel = LogLevel.INFO

    @model_validator(mode="before")
    @classmethod
    def reject_unknown_tactical_environment_variables(cls, data: Any) -> Any:
        """Reject process environment variables using the reserved prefix."""

        unknown = sorted(
            name
            for name in os.environ
            if name.startswith(TACTICAL_ENV_PREFIX) and name not in SUPPORTED_TACTICAL_ENV_VARS
        )
        if unknown:
            names = ", ".join(unknown)
            raise ValueError(f"Unknown TACTICAL_ environment variable(s): {names}")
        return data

    @model_validator(mode="after")
    def resolve_database_path(self) -> Settings:
        """Make relative database paths deterministic and validate production.

        Development and test paths are resolved relative to ``BACKEND_ROOT``.
        Production deployments must provide an absolute path explicitly.
        """

        configured_path = self.database_path.expanduser()

        if self.environment == Environment.PRODUCTION and not configured_path.is_absolute():
            raise ValueError("TACTICAL_DATABASE_PATH must be an absolute path in production")

        resolved_path = (
            configured_path
            if configured_path.is_absolute()
            else (BACKEND_ROOT / configured_path).resolve()
        )
        object.__setattr__(self, "database_path", resolved_path)
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings instance."""

    return Settings()
