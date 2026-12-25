"""Load, validate, save and watch the settings file."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from dash_app.core import log, paths, spec, store

_log = log.get("settings")
Listener = Callable[[str, Any], None]


class Unreadable(OSError):
    """The settings file is there, but something else holds on to it."""


class Settings:
    """Thread-safe settings with defaults for everything that is missing."""

    def __init__(self, file: Optional[Path] = None) -> None:
        self._file = file or paths.settings_file()
        self._lock = threading.RLock()
        self._listeners: List[Listener] = []
        self._values: Dict[str, Any] = {}
        self.recovered = False  # True when a damaged file was set aside
        self.unsaved = False    # True while the file does not have the newest values
        self.on_unsaved: Callable[[], None] = lambda: None
        self._load()

    def _load(self) -> None:
        try:
            raw = json.loads(self._read())
            if not isinstance(raw, dict):
                raise ValueError("settings must be an object")
        except FileNotFoundError:
            return
        except ValueError as error:
            _log.warning("Settings could not be read, using defaults: %s", error)
            self.recovered = True
            store.set_aside(self._file, "settings")
            return
        for key, value in raw.items():
            entry = spec.BY_KEY.get(key)
            if entry is None:
                continue
            try:
                self._values[key] = entry.clean(value)
            except (TypeError, ValueError) as error:
                _log.warning("Ignored a bad setting: %s", error)

    def _read(self) -> str:
        """A backup or a virus scanner may hold the file for a moment, so ask more than once."""
        for attempt in range(8):
            try:
                return self._file.read_text(encoding="utf-8")
            except FileNotFoundError:
                raise
            except OSError as error:
                last = error
                time.sleep(0.15)
        raise Unreadable(str(last)) from last

    def get(self, key: str) -> Any:
        with self._lock:
            return self._values.get(key, spec.BY_KEY[key].default)

    def set(self, key: str, value: Any) -> Any:
        """Validate, store and announce one change. Returns the stored value."""
        value = spec.BY_KEY[key].clean(value)
        with self._lock:
            if value == self.get(key) and not self.unsaved:
                return value
            self._values[key] = value
            self._save()
        self._announce(key, value)
        return value

    def update(self, values: Dict[str, Any]) -> None:
        for key, value in values.items():
            self.set(key, value)

    def reset(self, prefix: str = "") -> None:
        """Return settings to their defaults, optionally only one group."""
        with self._lock:
            changed = [k for k in self._values
                       if k.startswith(prefix) and k not in spec.KEEP_ON_RESET]
            for key in changed:
                del self._values[key]
            self._save()
        for key in changed:
            self._announce(key, self.get(key))

    def on_change(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def _announce(self, key: str, value: Any) -> None:
        for listener in list(self._listeners):
            listener(key, value)

    def _save(self) -> None:
        """A change holds until Dash closes even when the file cannot be written."""
        try:
            self._write()
            self.unsaved = False
        except OSError as error:
            _log.warning("Settings could not be saved: %s", error)
            told, self.unsaved = self.unsaved, True
            if not told:
                self.on_unsaved()

    def flush(self) -> None:
        """One more try before Dash closes."""
        with self._lock:
            if self.unsaved:
                self._save()

    def _write(self) -> None:
        """Write to a temporary file first, so a crash cannot leave half a file."""
        self._file.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=self._file.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                json.dump(self._values, out, indent=2, sort_keys=True, ensure_ascii=False)
            os.replace(name, self._file)
        finally:
            if os.path.exists(name):
                os.remove(name)
