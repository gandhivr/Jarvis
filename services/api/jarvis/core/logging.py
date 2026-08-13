"""Structured logging setup."""

import logging
import sys
from logging.handlers import RotatingFileHandler

from jarvis.core.config import get_settings


def setup_logging() -> None:
    settings = get_settings()
    log_dir = settings.resolved_logs_dir
    log_file = log_dir / "jarvis.log"

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger("jarvis")
    root.setLevel(logging.DEBUG if settings.debug else logging.INFO)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
