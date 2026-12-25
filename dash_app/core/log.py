"""File logging that never records keys, questions or answers."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler

from dash_app.core import paths

_SECRETS = re.compile(
    r"(gsk_[A-Za-z0-9]{6})[A-Za-z0-9]+"      # Groq
    r"|(AIza[A-Za-z0-9_-]{4})[A-Za-z0-9_-]+"  # Google
    r"|(Bearer\s+)\S+"
    r"|([?&]key=)[^&\s]+",
    re.IGNORECASE,
)


def redact(text: str) -> str:
    """Hide anything that looks like a key, keeping a short prefix for support."""
    return _SECRETS.sub(lambda m: next(g for g in m.groups() if g) + "[hidden]", text)


class _RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


def setup() -> logging.Logger:
    logger = logging.getLogger("dash")
    if logger.handlers:
        return logger
    try:
        handler: logging.Handler = RotatingFileHandler(
            paths.logs_dir() / "dash.log", maxBytes=512_000, backupCount=2, encoding="utf-8")
    except OSError:  # Dash says why when it opens, and that must not depend on a log
        handler = logging.NullHandler()
    handler.setFormatter(_RedactingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def get(name: str) -> logging.Logger:
    return logging.getLogger(f"dash.{name}")
