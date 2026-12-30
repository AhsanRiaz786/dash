"""File logging that never records keys, questions or answers."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler

from dash_app.core import paths

_SECRETS = re.compile(
    r"(gsk_[A-Za-z0-9]{6})[A-Za-z0-9]+"                       # Groq
    r"|(AIza[A-Za-z0-9_-]{4})[A-Za-z0-9_-]+"                  # Google
    r"|(\bsk_[A-Za-z0-9]{4})[A-Za-z0-9_-]{12,}"               # ElevenLabs
    r"|(\bsk-[A-Za-z0-9]{2})[A-Za-z0-9_-]{12,}"               # OpenAI and many others
    r"|((?:Bearer|Token)\s+)\S+"
    r"|(xi-api-key['\"]?\s*[:=]\s*['\"]?)[^\s'\",}]+"
    r"|(x-goog-api-key['\"]?\s*[:=]\s*['\"]?)[^\s'\",}]+"
    r"|([?&]key=)[^&\s]+",
    re.IGNORECASE,
)


_known: set = set()  # every key that Dash has held in its hands, only in memory


def hide(value: str) -> None:
    """From now on this value never reaches the log, whatever it looks like."""
    if len(value) >= 8:
        _known.add(value)


def redact(text: str) -> str:
    """Hide the keys of the person, and anything else that looks like one, keeping a short prefix for support."""
    for value in tuple(_known):
        text = text.replace(value, "[hidden]")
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
