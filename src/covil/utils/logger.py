"""Application logging configuration.

Provides a single :func:`setup_logging` entry point used at startup and a
:func:`get_logger` convenience used everywhere else. Logs go to both a rotating
file (under the user data directory) and the console.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from covil.config.constants import (
    LOG_BACKUP_COUNT,
    LOG_FILENAME,
    LOG_MAX_BYTES,
)
from covil.config.paths import get_paths

_LOGGER_NAME = "covil"
_CONFIGURED = False

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.INFO, *, log_dir: Path | None = None) -> logging.Logger:
    """Configure the root application logger exactly once.

    Args:
        level: Minimum level emitted to the console. The file always keeps DEBUG.
        log_dir: Override for the directory holding the log file (tests).

    Returns:
        The configured ``covil`` logger.
    """
    global _CONFIGURED
    logger = logging.getLogger(_LOGGER_NAME)

    if _CONFIGURED:
        return logger

    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # Console handler (respects requested level). In a frozen windowed build
    # there is no console: sys.stdout is None, so we skip it and rely on the
    # rotating file handler below.
    if sys.stdout is not None:
        console = logging.StreamHandler(stream=sys.stdout)
        console.setLevel(level)
        console.setFormatter(formatter)
        logger.addHandler(console)

    # Rotating file handler (always DEBUG for diagnostics).
    target_dir = log_dir or get_paths().logs_dir
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            target_dir / LOG_FILENAME,
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        # If the file handler cannot be created, the console handler remains.
        logger.warning("Could not create log file in %s", target_dir)

    _CONFIGURED = True
    logger.debug("Logging initialised at level %s", logging.getLevelName(level))
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under the ``covil`` namespace.

    Args:
        name: Optional dotted suffix, e.g. ``"services.youtube"``. When omitted,
            the root application logger is returned.
    """
    if not name:
        return logging.getLogger(_LOGGER_NAME)
    return logging.getLogger(f"{_LOGGER_NAME}.{name}")
