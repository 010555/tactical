"""Centralized logging configuration."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.config import LogLevel

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


@dataclass(slots=True)
class LoggingState:
    """Captured root-logger state for a single application lifecycle."""

    previous_level: int
    handler: logging.Handler | None = None


def configure_logging(level: LogLevel) -> LoggingState:
    """Configure the root logger for the application.

    The function is intentionally conservative: it sets the root level and
    installs a stream handler only when the process has no root handler. This
    keeps test runners and container runtimes free to provide their own
    handlers without duplicate output.

    The returned state must be passed to :func:`restore_logging` during
    application shutdown.
    """

    root_logger = logging.getLogger()
    previous_level = root_logger.level
    root_logger.setLevel(level.value)

    if root_logger.handlers:
        return LoggingState(previous_level=previous_level)

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(handler)
    return LoggingState(previous_level=previous_level, handler=handler)


def restore_logging(state: LoggingState) -> None:
    """Restore root-logger state captured by :func:`configure_logging`."""

    root_logger = logging.getLogger()
    root_logger.setLevel(state.previous_level)

    if state.handler is not None and state.handler in root_logger.handlers:
        root_logger.removeHandler(state.handler)
