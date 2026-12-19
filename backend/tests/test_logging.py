"""Tests for centralized logging configuration."""

from __future__ import annotations

import io
import logging

import pytest
from fastapi.testclient import TestClient

from app.config import LogLevel, Settings
from app.logging import configure_logging, restore_logging
from app.main import create_app


def _restore_logger(logger: logging.Logger, level: int, handlers: list[logging.Handler]) -> None:
    logger.setLevel(level)
    for handler in list(logger.handlers):
        if handler not in handlers:
            logger.removeHandler(handler)
    for handler in handlers:
        if handler not in logger.handlers:
            logger.addHandler(handler)


def _make_record(name: str, message: str) -> logging.LogRecord:
    return logging.LogRecord(
        name=name,
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )


def test_configure_logging_sets_and_restores_root_level() -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)
    state = None

    try:
        state = configure_logging(LogLevel.DEBUG)

        assert root_logger.level == logging.DEBUG
        assert root_logger.handlers
    finally:
        if state is not None:
            restore_logging(state)
        _restore_logger(root_logger, previous_level, previous_handlers)

    assert root_logger.level == previous_level
    assert root_logger.handlers == previous_handlers


def test_configure_logging_installs_formatted_handler_when_root_has_none() -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)

    for handler in previous_handlers:
        root_logger.removeHandler(handler)

    state = None
    try:
        state = configure_logging(LogLevel.INFO)

        assert len(root_logger.handlers) == 1
        assert state.handler is not None
        formatted = state.handler.format(_make_record("app.test", "formatted output"))
        assert "INFO" in formatted
        assert "app.test" in formatted
        assert "formatted output" in formatted
    finally:
        if state is not None:
            restore_logging(state)
        _restore_logger(root_logger, previous_level, previous_handlers)

    assert root_logger.handlers == previous_handlers


def test_configure_logging_preserves_preexisting_handler() -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)
    external_handler = logging.StreamHandler()
    external_handler.setLevel(logging.ERROR)
    external_handler.setFormatter(logging.Formatter("%(message)s"))
    root_logger.addHandler(external_handler)
    state = None

    try:
        state = configure_logging(LogLevel.DEBUG)

        assert root_logger.level == logging.DEBUG
        assert external_handler in root_logger.handlers
        assert state.handler is None
        assert external_handler.level == logging.ERROR
        assert external_handler.formatter is not None
        assert external_handler.format(_make_record("external", "external output")) == (
            "external output"
        )
    finally:
        root_logger.removeHandler(external_handler)
        if state is not None:
            restore_logging(state)
        _restore_logger(root_logger, previous_level, previous_handlers)


def test_restore_logging_removes_only_tactical_handler() -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)

    for handler in previous_handlers:
        root_logger.removeHandler(handler)

    external_handler = logging.NullHandler()
    state = None
    try:
        state = configure_logging(LogLevel.INFO)
        assert state.handler is not None
        tactical_handler = state.handler
        root_logger.addHandler(external_handler)

        restore_logging(state)

        assert tactical_handler not in root_logger.handlers
        assert external_handler in root_logger.handlers
    finally:
        root_logger.removeHandler(external_handler)
        if state is not None:
            restore_logging(state)
        _restore_logger(root_logger, previous_level, previous_handlers)


def test_repeated_configuration_does_not_duplicate_output() -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)

    for handler in previous_handlers:
        root_logger.removeHandler(handler)

    state = None
    try:
        state = configure_logging(LogLevel.INFO)
        configure_logging(LogLevel.INFO)

        assert len(root_logger.handlers) == 1
        assert state.handler is not None
        stream = io.StringIO()
        state.handler.setStream(stream)

        logging.getLogger("app.test").info("single line")

        assert stream.getvalue().count("single line") == 1
    finally:
        if state is not None:
            restore_logging(state)
        _restore_logger(root_logger, previous_level, previous_handlers)


def test_application_lifecycle_logs_startup_and_shutdown(
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="app.main"):
        with TestClient(create_app(settings)) as client:
            client.get("/health/live")

    messages = [record.message for record in caplog.records if record.name == "app.main"]
    assert "Tactical backend starting" in messages
    assert "Tactical backend stopped" in messages
    assert messages.index("Tactical backend starting") < messages.index("Tactical backend stopped")


def test_sequential_lifecycles_do_not_leak_logging_state(settings: Settings) -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)

    try:
        for _ in range(2):
            with TestClient(create_app(settings)) as client:
                client.get("/health/live")

            assert root_logger.level == previous_level
            assert root_logger.handlers == previous_handlers
    finally:
        _restore_logger(root_logger, previous_level, previous_handlers)


def test_shutdown_cleanup_runs_when_shutdown_logging_fails(
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
) -> None:
    root_logger = logging.getLogger()
    previous_level = root_logger.level
    previous_handlers = list(root_logger.handlers)
    main_logger = logging.getLogger("app.main")
    original_info = main_logger.info

    def failing_info(message: object, *args: object, **kwargs: object) -> None:
        if message == "Tactical backend stopped":
            raise RuntimeError("shutdown logging failed")
        original_info(message, *args, **kwargs)

    monkeypatch.setattr(main_logger, "info", failing_info)

    try:
        with pytest.raises(RuntimeError, match="shutdown logging failed"):
            with TestClient(create_app(settings)):
                pass

        assert root_logger.level == previous_level
        assert root_logger.handlers == previous_handlers
    finally:
        _restore_logger(root_logger, previous_level, previous_handlers)
