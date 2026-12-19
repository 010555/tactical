"""Tests for validated application settings."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import BACKEND_ROOT, Environment, LogLevel, Settings, get_settings


def test_defaults_are_applied() -> None:
    settings = Settings(_env_file=None)

    assert settings.environment == Environment.DEVELOPMENT
    assert settings.database_path == (BACKEND_ROOT / "var/tactical.db").resolve()
    assert settings.sqlite_busy_timeout_ms == 5000
    assert settings.log_level == LogLevel.INFO


def test_environment_variables_override_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "custom.db"
    monkeypatch.setenv("TACTICAL_ENVIRONMENT", "test")
    monkeypatch.setenv("TACTICAL_DATABASE_PATH", str(database_path))
    monkeypatch.setenv("TACTICAL_SQLITE_BUSY_TIMEOUT_MS", "1500")
    monkeypatch.setenv("TACTICAL_LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)

    assert settings.environment == Environment.TEST
    assert settings.database_path == database_path
    assert settings.sqlite_busy_timeout_ms == 1500
    assert settings.log_level == LogLevel.DEBUG


def test_values_are_loaded_from_explicit_dotenv_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TACTICAL_ENVIRONMENT=test\n"
        "TACTICAL_DATABASE_PATH=data/from-dotenv/tactical.db\n"
        "TACTICAL_SQLITE_BUSY_TIMEOUT_MS=2500\n"
        "TACTICAL_LOG_LEVEL=WARNING\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.environment == Environment.TEST
    assert settings.database_path == (BACKEND_ROOT / "data/from-dotenv/tactical.db").resolve()
    assert settings.sqlite_busy_timeout_ms == 2500
    assert settings.log_level == LogLevel.WARNING


def test_environment_variables_override_dotenv_values(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "TACTICAL_ENVIRONMENT=development\n"
        "TACTICAL_DATABASE_PATH=data/from-dotenv/tactical.db\n"
        "TACTICAL_SQLITE_BUSY_TIMEOUT_MS=1000\n"
        "TACTICAL_LOG_LEVEL=INFO\n",
        encoding="utf-8",
    )
    database_path = tmp_path / "from-environment.db"
    monkeypatch.setenv("TACTICAL_ENVIRONMENT", "test")
    monkeypatch.setenv("TACTICAL_DATABASE_PATH", str(database_path))
    monkeypatch.setenv("TACTICAL_SQLITE_BUSY_TIMEOUT_MS", "3000")
    monkeypatch.setenv("TACTICAL_LOG_LEVEL", "ERROR")

    settings = Settings(_env_file=env_file)

    assert settings.environment == Environment.TEST
    assert settings.database_path == database_path
    assert settings.sqlite_busy_timeout_ms == 3000
    assert settings.log_level == LogLevel.ERROR


def test_unknown_tactical_environment_variable_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TACTICAL_UNKNOWN_SETTING", "value")

    with pytest.raises(ValidationError, match="TACTICAL_UNKNOWN_SETTING"):
        Settings(_env_file=None)


def test_unknown_dotenv_key_remains_rejected(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("TACTICAL_UNKNOWN_SETTING=value\n", encoding="utf-8")

    with pytest.raises(ValidationError, match="extra_forbidden"):
        Settings(_env_file=env_file)


def test_unknown_constructor_argument_remains_rejected() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        Settings(_env_file=None, unexpected_setting="value")


def test_unrelated_environment_variables_are_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("UNRELATED_SETTING", "value")
    monkeypatch.setenv("TACTICALX_UNKNOWN_SETTING", "value")

    settings = Settings(_env_file=None)

    assert settings.environment == Environment.DEVELOPMENT
    assert settings.database_path == (BACKEND_ROOT / "var/tactical.db").resolve()
    assert settings.sqlite_busy_timeout_ms == 5000
    assert settings.log_level == LogLevel.INFO


def test_dotenv_is_not_read_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / ".env").write_text(
        "TACTICAL_ENVIRONMENT=production\nTACTICAL_LOG_LEVEL=DEBUG\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    settings = Settings(_env_file=None)

    assert settings.environment == Environment.DEVELOPMENT
    assert settings.log_level == LogLevel.INFO


def test_relative_database_path_is_independent_of_working_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TACTICAL_DATABASE_PATH", "data/tactical.db")

    settings = Settings(_env_file=None)

    assert settings.database_path == (BACKEND_ROOT / "data/tactical.db").resolve()


def test_production_requires_absolute_database_path() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment=Environment.PRODUCTION,
            database_path=Path("relative/tactical.db"),
        )


def test_production_accepts_absolute_database_path(tmp_path: Path) -> None:
    database_path = tmp_path / "tactical.db"

    settings = Settings(
        _env_file=None,
        environment=Environment.PRODUCTION,
        database_path=database_path,
    )

    assert settings.database_path == database_path


@pytest.mark.parametrize("timeout", [0, 60001])
def test_busy_timeout_must_be_within_supported_range(timeout: int) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, sqlite_busy_timeout_ms=timeout)


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="staging")


def test_invalid_log_level_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, log_level="TRACE")


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    database_path = tmp_path / "cached.db"
    monkeypatch.setenv("TACTICAL_ENVIRONMENT", "test")
    monkeypatch.setenv("TACTICAL_DATABASE_PATH", str(database_path))
    monkeypatch.setenv("TACTICAL_SQLITE_BUSY_TIMEOUT_MS", "500")
    monkeypatch.setenv("TACTICAL_LOG_LEVEL", "INFO")

    first = get_settings()
    second = get_settings()

    assert first is second
    assert first.database_path == database_path

    get_settings.cache_clear()
    monkeypatch.setenv("TACTICAL_DATABASE_PATH", str(tmp_path / "other.db"))

    assert get_settings() is not first
