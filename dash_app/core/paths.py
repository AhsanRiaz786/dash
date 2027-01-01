"""Where Dash keeps its files on each platform.

Everything a person creates lives under one data folder, so "delete my data"
is a single, honest operation. Set DASH_HOME to use another folder.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def place() -> Path:
    """The data folder, whether it is there yet or not."""
    override = os.environ.get("DASH_HOME", "").strip()
    if override:
        root = Path(override)
    elif sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "Dash"
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support" / "Dash"
    else:
        xdg = os.environ.get("XDG_DATA_HOME", "").strip()
        base = Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".local" / "share"
        root = base / "dash"
    return root


def data_dir() -> Path:
    root = place()
    root.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        try:
            os.chmod(root, 0o700)
        except OSError:
            pass
    return root


def sub_dir(name: str) -> Path:
    path = data_dir() / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def own_questions_file() -> Path:
    return data_dir() / "my-questions.json"


def waiting_file() -> Path:
    """Names of documents that still have to be read."""
    return data_dir() / "waiting.json"


def settings_file() -> Path:
    return data_dir() / "settings.json"


def models_dir() -> Path:
    override = os.environ.get("DASH_MODELS", "").strip()
    return Path(override) if override else sub_dir("models")


def documents_dir() -> Path:
    return sub_dir("documents")


def logs_dir() -> Path:
    return sub_dir("logs")


def database_file() -> Path:
    return data_dir() / "dash.db"


def asset(*parts: str) -> Path:
    """A read-only file that ships inside the app."""
    return Path(__file__).resolve().parent.parent.joinpath("assets", *parts)


def licences_file() -> Path:
    """Written by the installer build; not there when running from source."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2] / "build")) / "LICENCES.txt"
