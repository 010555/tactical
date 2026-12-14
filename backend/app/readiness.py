"""Read-only readiness checks for the database foundation.

MILESTONE-01 Stage 1 deliberately does not implement connection management,
migrations, or the business schema. This module only verifies that an existing
database is readable and that its migration-tracking metadata is structurally
consistent. Stage 2 extends readiness with exact migration-file and checksum
validation.

Readiness opens SQLite with ``mode=ro`` so it never changes schema or data and
never runs migrations. It also enables foreign-key enforcement on the
readiness connection. SQLite may still create or update the transient ``-wal``
and ``-shm`` coordination files while reading a WAL database. The database
directory must therefore be writable by the readiness process.
"""

from __future__ import annotations

import sqlite3
from enum import StrEnum
from pathlib import Path

from app.config import Settings

TRACKING_TABLE = "schema_migrations"


class ReadinessFailureReason(StrEnum):
    """Safe, non-sensitive reasons for a failed readiness check."""

    DATABASE_FILE_MISSING = "database_file_missing"
    MIGRATION_TRACKING_TABLE_MISSING = "migration_tracking_table_missing"
    DATABASE_NOT_ACCESSIBLE = "database_not_accessible"
    MIGRATIONS_EMPTY = "migrations_empty"
    TRACKING_METADATA_INVALID = "tracking_metadata_invalid"
    MIGRATION_VERSIONS_NOT_CONTIGUOUS = "migration_versions_not_contiguous"
    MIGRATION_NAME_MISSING = "migration_name_missing"
    MIGRATION_CHECKSUM_MISSING = "migration_checksum_missing"
    MIGRATION_APPLIED_AT_MISSING = "migration_applied_at_missing"


class NotReadyError(Exception):
    """Raised when the application is not ready to serve requests."""

    def __init__(self, message: str, reason: ReadinessFailureReason) -> None:
        super().__init__(message)
        self.reason = reason


def _open_read_only(database_path: Path, timeout_seconds: float) -> sqlite3.Connection:
    """Open an existing SQLite database read-only with foreign keys enabled.

    ``mode=ro`` prevents schema and data writes. It does not prevent SQLite
    from creating or updating WAL/SHM coordination files. Foreign-key
    enforcement is connection-scoped, so it is enabled and verified here
    instead of relying on database-level configuration.
    """

    uri = f"{database_path.as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True, timeout=timeout_seconds)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()
        if foreign_keys is None or foreign_keys[0] != 1:
            raise sqlite3.Error("SQLite foreign key enforcement could not be enabled")
    except BaseException:
        connection.close()
        raise
    return connection


def _validate_tracking_rows(rows: list[tuple[object, ...]]) -> None:
    """Validate migration-tracking metadata without applying migrations."""

    if not rows:
        raise NotReadyError(
            "no migrations have been applied", ReadinessFailureReason.MIGRATIONS_EMPTY
        )

    expected_version = 1
    for row in rows:
        if len(row) != 4:
            raise NotReadyError(
                "migration tracking metadata is invalid",
                ReadinessFailureReason.TRACKING_METADATA_INVALID,
            )

        version, name, checksum, applied_at = row
        if not isinstance(version, int) or version != expected_version:
            raise NotReadyError(
                "migration versions are not contiguous",
                ReadinessFailureReason.MIGRATION_VERSIONS_NOT_CONTIGUOUS,
            )

        if not isinstance(name, str) or not name:
            raise NotReadyError(
                "migration name is missing",
                ReadinessFailureReason.MIGRATION_NAME_MISSING,
            )

        if not isinstance(checksum, str) or not checksum:
            raise NotReadyError(
                "migration checksum is missing",
                ReadinessFailureReason.MIGRATION_CHECKSUM_MISSING,
            )

        if not isinstance(applied_at, str) or not applied_at:
            raise NotReadyError(
                "migration application time is missing",
                ReadinessFailureReason.MIGRATION_APPLIED_AT_MISSING,
            )

        expected_version += 1


def check_database_ready(settings: Settings) -> None:
    """Raise :class:`NotReadyError` unless the database is ready.

    The check never creates the database, runs migrations, or changes schema or
    data. SQLite may create or update transient ``-wal``/``-shm`` files when
    the database uses WAL mode.
    """

    database_path = settings.database_path
    if not database_path.is_file():
        raise NotReadyError(
            "database file is missing", ReadinessFailureReason.DATABASE_FILE_MISSING
        )

    timeout_seconds = settings.sqlite_busy_timeout_ms / 1000

    try:
        connection = _open_read_only(database_path, timeout_seconds)
        try:
            tracking_table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (TRACKING_TABLE,),
            ).fetchone()
            if tracking_table is None:
                raise NotReadyError(
                    "migration tracking table is missing",
                    ReadinessFailureReason.MIGRATION_TRACKING_TABLE_MISSING,
                )

            rows = connection.execute(
                f"SELECT version, name, checksum, applied_at FROM {TRACKING_TABLE} ORDER BY version"
            ).fetchall()
        finally:
            connection.close()
    except NotReadyError:
        raise
    except (OSError, sqlite3.Error, ValueError) as exc:
        raise NotReadyError(
            "database is not accessible",
            ReadinessFailureReason.DATABASE_NOT_ACCESSIBLE,
        ) from exc

    _validate_tracking_rows(rows)
