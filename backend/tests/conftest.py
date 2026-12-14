"""Shared pytest fixtures for backend tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Environment, Settings, get_settings
from app.main import create_app

SETTINGS_ENV_VARS = (
    "TACTICAL_ENVIRONMENT",
    "TACTICAL_DATABASE_PATH",
    "TACTICAL_SQLITE_BUSY_TIMEOUT_MS",
    "TACTICAL_LOG_LEVEL",
)


@pytest.fixture(autouse=True)
def isolate_settings_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Prevent host environment variables from influencing settings tests."""

    for name in SETTINGS_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Return test settings pointing at a unique temporary database."""

    return Settings(
        _env_file=None,
        environment=Environment.TEST,
        database_path=tmp_path / "tactical.db",
        sqlite_busy_timeout_ms=500,
    )


@pytest.fixture
def application(settings: Settings) -> FastAPI:
    """Return a FastAPI application configured with test settings."""

    return create_app(settings)


@pytest.fixture
def client(application: FastAPI) -> Iterator[TestClient]:
    """Return a test client with lifespan handling enabled."""

    with TestClient(application) as test_client:
        yield test_client
