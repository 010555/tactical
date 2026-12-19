"""Tests for application creation and infrastructure health endpoints."""

from __future__ import annotations

import hashlib
import logging
import os
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import readiness
from app.config import Environment, Settings
from app.main import app as module_app
from app.main import create_app

TRACKING_TABLE_SQL = """
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL
)
"""

READINESS_LOGGER = "app.api.health"


def _readiness_warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if record.name == READINESS_LOGGER and record.levelno == logging.WARNING
    ]


def _resolve_openapi_schema(
    spec: dict[str, Any],
    schema: dict[str, Any],
) -> dict[str, Any]:
    """Resolve a component ``$ref`` in an OpenAPI schema."""

    reference = schema.get("$ref")
    if reference is None:
        return schema

    prefix = "#/components/schemas/"
    assert isinstance(reference, str)
    assert reference.startswith(prefix)
    return spec["components"]["schemas"][reference.removeprefix(prefix)]


def _create_tracking_database(
    path: Path,
    versions: tuple[int, ...] = (1,),
    *,
    wal: bool = False,
) -> None:
    connection = sqlite3.connect(path)
    try:
        if wal:
            connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(TRACKING_TABLE_SQL)
        for version in versions:
            connection.execute(
                "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
                "VALUES (?, ?, ?, ?)",
                (
                    version,
                    f"migration_{version}",
                    "a" * 64,
                    "2026-12-07T00:00:00.000Z",
                ),
            )
        connection.commit()
    finally:
        connection.close()


def _schema_snapshot(path: Path) -> list[tuple[object, ...]]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_master "
            "WHERE type IN ('table', 'index', 'trigger', 'view') "
            "ORDER BY type, name, tbl_name, sql"
        ).fetchall()
    finally:
        connection.close()


def _header_metadata(path: Path) -> tuple[int, int]:
    connection = sqlite3.connect(path)
    try:
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        application_id = connection.execute("PRAGMA application_id").fetchone()[0]
    finally:
        connection.close()
    return user_version, application_id


def _database_entries(path: Path) -> set[str]:
    """Return the database file and any SQLite sidecar files in its directory."""

    return {entry.name for entry in path.parent.iterdir() if entry.name.startswith(path.name)}


def _file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _migration_rows(path: Path) -> list[tuple[object, ...]]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(
            "SELECT version, name, checksum, applied_at FROM schema_migrations ORDER BY version"
        ).fetchall()
    finally:
        connection.close()


def _application_rows(path: Path) -> list[tuple[object, ...]]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT id, value FROM application_data ORDER BY id").fetchall()
    finally:
        connection.close()


class _FakeCursor:
    def __init__(self, row: tuple[int, ...]) -> None:
        self._row = row

    def fetchone(self) -> tuple[int, ...]:
        return self._row


class _FakeConnection:
    """Minimal connection double for foreign-key setup failure tests."""

    def __init__(self, *, fail_on: str | None, foreign_keys: int) -> None:
        self.fail_on = fail_on
        self.foreign_keys = foreign_keys
        self.closed = False
        self.statements: list[str] = []

    def execute(self, statement: str) -> _FakeCursor:
        self.statements.append(statement)
        if statement == self.fail_on:
            raise sqlite3.OperationalError("simulated PRAGMA failure")
        return _FakeCursor((self.foreign_keys,))

    def close(self) -> None:
        self.closed = True


def test_create_app_uses_injected_settings(settings: Settings) -> None:
    application = create_app(settings)

    assert isinstance(application, FastAPI)
    assert application.state.settings is settings
    assert application.title == "Tactical API"
    assert application.version == "0.1.0"


def test_module_level_application_exists() -> None:
    assert isinstance(module_app, FastAPI)
    assert module_app.title == "Tactical API"


def test_liveness_does_not_require_a_database(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ok"}}


def test_readiness_reports_missing_database(client: TestClient, settings: Settings) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "success": False,
        "error": {
            "code": "NOT_READY",
            "message": "Service is not ready.",
            "details": None,
        },
    }
    assert str(settings.database_path) not in response.text
    assert "sqlite" not in response.text.lower()
    assert not settings.database_path.exists()


def test_readiness_reports_empty_database(client: TestClient, settings: Settings) -> None:
    settings.database_path.touch()
    assert settings.database_path.stat().st_size == 0

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert settings.database_path.exists()
    assert settings.database_path.stat().st_size == 0


def test_readiness_reports_ready_with_valid_tracking_state(
    client: TestClient,
    settings: Settings,
) -> None:
    _create_tracking_database(settings.database_path)

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ready"}}


def test_readiness_reports_ready_with_valid_wal_database(
    client: TestClient,
    settings: Settings,
) -> None:
    _create_tracking_database(settings.database_path, wal=True)

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"status": "ready"}}


def test_readiness_connection_enables_foreign_keys(tmp_path: Path) -> None:
    database_path = tmp_path / "tactical.db"
    _create_tracking_database(database_path)

    connection = readiness._open_read_only(database_path, 0.5)
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone() == (1,)
    finally:
        connection.close()


def test_readiness_connection_remains_read_only(tmp_path: Path) -> None:
    database_path = tmp_path / "tactical.db"
    _create_tracking_database(database_path)

    connection = readiness._open_read_only(database_path, 0.5)
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone() == (1,)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            connection.execute(
                "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
                "VALUES (?, ?, ?, ?)",
                (2, "migration_2", "b" * 64, "2026-12-07T00:00:00.000Z"),
            )
    finally:
        connection.close()


def test_readiness_check_uses_a_foreign_key_enabled_connection(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _create_tracking_database(settings.database_path)
    observed_foreign_keys: list[int] = []
    open_read_only = readiness._open_read_only

    def observe_connection(database_path: Path, timeout_seconds: float) -> sqlite3.Connection:
        connection = open_read_only(database_path, timeout_seconds)
        row = connection.execute("PRAGMA foreign_keys").fetchone()
        assert row is not None
        observed_foreign_keys.append(row[0])
        return connection

    monkeypatch.setattr(readiness, "_open_read_only", observe_connection)

    readiness.check_database_ready(settings)

    assert observed_foreign_keys == [1]


@pytest.mark.parametrize(
    ("fail_on", "foreign_keys", "expected_statements"),
    [
        ("PRAGMA foreign_keys = ON", 1, ["PRAGMA foreign_keys = ON"]),
        (None, 0, ["PRAGMA foreign_keys = ON", "PRAGMA foreign_keys"]),
    ],
)
def test_readiness_connection_closes_on_foreign_key_setup_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fail_on: str | None,
    foreign_keys: int,
    expected_statements: list[str],
) -> None:
    fake_connection = _FakeConnection(fail_on=fail_on, foreign_keys=foreign_keys)
    monkeypatch.setattr(sqlite3, "connect", lambda *args, **kwargs: fake_connection)

    with pytest.raises(sqlite3.Error):
        readiness._open_read_only(tmp_path / "tactical.db", 0.5)

    assert fake_connection.statements == expected_statements
    assert fake_connection.closed


def test_readiness_rejects_empty_tracking_table(
    client: TestClient,
    settings: Settings,
) -> None:
    _create_tracking_database(settings.database_path, versions=())

    response = client.get("/health/ready")

    assert response.status_code == 503


def test_readiness_rejects_non_contiguous_versions(
    client: TestClient,
    settings: Settings,
) -> None:
    _create_tracking_database(settings.database_path, versions=(1, 3))

    response = client.get("/health/ready")

    assert response.status_code == 503


def test_readiness_rejects_invalid_tracking_metadata(
    client: TestClient,
    settings: Settings,
) -> None:
    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute(TRACKING_TABLE_SQL)
        connection.execute(
            "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
            "VALUES (?, ?, ?, ?)",
            (1, "migration_1", "", "2026-12-07T00:00:00.000Z"),
        )
        connection.commit()
    finally:
        connection.close()

    response = client.get("/health/ready")

    assert response.status_code == 503


def test_readiness_accepts_a_directory_path_as_not_ready(tmp_path: Path) -> None:
    settings = Settings(
        _env_file=None,
        environment=Environment.TEST,
        database_path=tmp_path,
    )
    application = create_app(settings)

    with TestClient(application) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503


def test_readiness_rejects_database_without_tracking_table(
    client: TestClient,
    settings: Settings,
) -> None:
    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")
        connection.commit()
    finally:
        connection.close()

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "success": False,
        "error": {
            "code": "NOT_READY",
            "message": "Service is not ready.",
            "details": None,
        },
    }


def test_readiness_rejects_corrupt_database(
    client: TestClient,
    settings: Settings,
) -> None:
    settings.database_path.write_bytes(b"not a sqlite database")

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "success": False,
        "error": {
            "code": "NOT_READY",
            "message": "Service is not ready.",
            "details": None,
        },
    }
    assert str(settings.database_path) not in response.text
    assert "sqlite" not in response.text.lower()


def test_readiness_does_not_modify_the_database(
    client: TestClient,
    settings: Settings,
) -> None:
    database_path = settings.database_path
    _create_tracking_database(database_path, wal=True)

    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            "CREATE TABLE application_data (id INTEGER PRIMARY KEY, value TEXT NOT NULL)"
        )
        connection.execute("INSERT INTO application_data (id, value) VALUES (1, 'unchanged')")
        connection.commit()
    finally:
        connection.close()

    schema_before = _schema_snapshot(database_path)
    migrations_before = _migration_rows(database_path)
    application_before = _application_rows(database_path)
    digest_before = _file_digest(database_path)
    header_before = _header_metadata(database_path)
    entries_before = _database_entries(database_path)

    response = client.get("/health/ready")

    entries_after = _database_entries(database_path)
    digest_after = _file_digest(database_path)

    assert response.status_code == 200
    assert digest_after == digest_before
    new_entries = entries_after - entries_before
    assert new_entries <= {f"{database_path.name}-wal", f"{database_path.name}-shm"}
    assert _schema_snapshot(database_path) == schema_before
    assert _header_metadata(database_path) == header_before
    assert _migration_rows(database_path) == migrations_before
    assert _application_rows(database_path) == application_before


def test_readiness_does_not_apply_pending_migrations(
    client: TestClient,
    settings: Settings,
) -> None:
    _create_tracking_database(settings.database_path, versions=())
    schema_before = _schema_snapshot(settings.database_path)

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert _schema_snapshot(settings.database_path) == schema_before
    assert _migration_rows(settings.database_path) == []


def test_readiness_reads_uncheckpointed_wal_frames(
    client: TestClient,
    settings: Settings,
) -> None:
    _create_tracking_database(settings.database_path, wal=True)

    writer = sqlite3.connect(settings.database_path)
    try:
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute(
            "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
            "VALUES (?, ?, ?, ?)",
            (3, "migration_3", "c" * 64, "2026-12-07T00:00:01.000Z"),
        )
        writer.commit()

        # Version 3 exists only in the uncheckpointed WAL. A correct probe sees
        # non-contiguous versions [1, 3] and reports not ready; an immutable
        # read would ignore the WAL and incorrectly report ready.
        response = client.get("/health/ready")
    finally:
        writer.close()

    assert response.status_code == 503


@pytest.mark.skipif(
    not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="directory permissions are not enforced when running as root",
)
def test_readiness_reports_not_ready_when_wal_coordination_is_unavailable(
    tmp_path: Path,
) -> None:
    database_dir = tmp_path / "database"
    database_dir.mkdir()
    database_path = database_dir / "tactical.db"
    _create_tracking_database(database_path, wal=True)
    assert _database_entries(database_path) == {database_path.name}

    settings = Settings(
        _env_file=None,
        environment=Environment.TEST,
        database_path=database_path,
        sqlite_busy_timeout_ms=100,
    )
    application = create_app(settings)

    database_dir.chmod(0o555)
    try:
        with TestClient(application) as client:
            response = client.get("/health/ready")
    finally:
        database_dir.chmod(0o755)

    assert response.status_code == 503
    assert response.json() == {
        "success": False,
        "error": {
            "code": "NOT_READY",
            "message": "Service is not ready.",
            "details": None,
        },
    }


def test_readiness_logs_safe_reason_for_missing_database(
    client: TestClient,
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger=READINESS_LOGGER):
        response = client.get("/health/ready")

    assert response.status_code == 503
    warnings = _readiness_warnings(caplog)
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert "database_file_missing" in message
    assert str(settings.database_path) not in message


def test_readiness_logs_safe_reason_for_corrupt_database(
    client: TestClient,
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    settings.database_path.write_bytes(b"not a sqlite database")

    with caplog.at_level(logging.WARNING, logger=READINESS_LOGGER):
        response = client.get("/health/ready")

    assert response.status_code == 503
    warnings = _readiness_warnings(caplog)
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert "database_not_accessible" in message
    assert str(settings.database_path) not in message
    assert "file is not a database" not in message
    assert "sqlite" not in message.lower()
    assert "select" not in message.lower()


def test_readiness_logs_distinct_reason_for_invalid_metadata(
    client: TestClient,
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute(TRACKING_TABLE_SQL)
        connection.execute(
            "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
            "VALUES (?, ?, ?, ?)",
            (1, "migration_1", "", "2026-12-07T00:00:00.000Z"),
        )
        connection.commit()
    finally:
        connection.close()

    with caplog.at_level(logging.WARNING, logger=READINESS_LOGGER):
        response = client.get("/health/ready")

    assert response.status_code == 503
    warnings = _readiness_warnings(caplog)
    assert len(warnings) == 1
    assert "migration_checksum_missing" in warnings[0].getMessage()


def test_readiness_success_emits_no_warning(
    client: TestClient,
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _create_tracking_database(settings.database_path)

    with caplog.at_level(logging.WARNING, logger=READINESS_LOGGER):
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert _readiness_warnings(caplog) == []


def test_readiness_failure_keeps_generic_response_and_logs_reason(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger=READINESS_LOGGER):
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "success": False,
        "error": {
            "code": "NOT_READY",
            "message": "Service is not ready.",
            "details": None,
        },
    }
    warnings = _readiness_warnings(caplog)
    assert len(warnings) == 1
    assert "database_file_missing" in warnings[0].getMessage()


def test_readiness_failure_emits_single_warning(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger=READINESS_LOGGER):
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert len(_readiness_warnings(caplog)) == 1


def test_openapi_documents_liveness_success_response(client: TestClient) -> None:
    spec = client.app.openapi()
    operation = spec["paths"]["/health/live"]["get"]

    assert "200" in operation["responses"]
    assert "503" not in operation["responses"]

    schema = _resolve_openapi_schema(
        spec,
        operation["responses"]["200"]["content"]["application/json"]["schema"],
    )
    assert set(schema["required"]) == {"success", "data"}
    assert schema["properties"]["success"]["const"] is True

    data_schema = _resolve_openapi_schema(spec, schema["properties"]["data"])
    assert data_schema["required"] == ["status"]
    assert data_schema["properties"]["status"]["const"] == "ok"


def test_openapi_documents_readiness_success_response(client: TestClient) -> None:
    spec = client.app.openapi()
    operation = spec["paths"]["/health/ready"]["get"]

    assert "200" in operation["responses"]

    schema = _resolve_openapi_schema(
        spec,
        operation["responses"]["200"]["content"]["application/json"]["schema"],
    )
    assert set(schema["required"]) == {"success", "data"}
    assert schema["properties"]["success"]["const"] is True

    data_schema = _resolve_openapi_schema(spec, schema["properties"]["data"])
    assert data_schema["required"] == ["status"]
    assert data_schema["properties"]["status"]["const"] == "ready"


def test_openapi_documents_readiness_not_ready_response(client: TestClient) -> None:
    spec = client.app.openapi()
    operation = spec["paths"]["/health/ready"]["get"]

    assert "503" in operation["responses"]

    schema = _resolve_openapi_schema(
        spec,
        operation["responses"]["503"]["content"]["application/json"]["schema"],
    )
    assert set(schema["required"]) == {"success", "error"}
    assert schema["properties"]["success"]["const"] is False

    error_schema = _resolve_openapi_schema(spec, schema["properties"]["error"])
    assert set(error_schema["required"]) == {"code", "message", "details"}
    assert error_schema["properties"]["code"]["const"] == "NOT_READY"
    assert error_schema["properties"]["message"]["type"] == "string"
    assert error_schema["properties"]["details"]["type"] == "null"


def test_openapi_health_response_descriptions(client: TestClient) -> None:
    spec = client.app.openapi()

    live_responses = spec["paths"]["/health/live"]["get"]["responses"]
    ready_responses = spec["paths"]["/health/ready"]["get"]["responses"]

    assert live_responses["200"]["description"] == "Process is alive."
    assert ready_responses["200"]["description"] == "Service is ready."
    assert ready_responses["503"]["description"] == "Service is not ready."


def test_openapi_json_endpoint_is_available(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    assert "/health/live" in document["paths"]
    assert "/health/ready" in document["paths"]
