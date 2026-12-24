"""Load, validate, save and watch the settings file."""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from dash_app.core import log, paths, spec

_log = log.get("settings")
Listener = Callable[[str, Any], None]


class Settings:
    """Thread-safe settings with defaults for everything that is missing."""

    def __init__(self, file: Optional[Path] = None) -> None:
        self._file = file or paths.settings_file()
        self._lock = threading.RLock()
        self._listeners: List[Listener] = []
        self._values: Dict[str, Any] = {}
        self.recovered = False  # True when a damaged file was set aside
        self._load()

    def _load(self) -> None:
        try:
            raw = json.loads(self._file.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("settings must be an object")
        except FileNotFoundError:
            return
        except (OSError, ValueError) as error:
            _log.warning("Settings could not be read, using defaults: %s", error)
            self.recovered = True
            try:
                os.replace(self._file, self._file.with_suffix(".damaged.json"))
            except OSError:
                pass
            return
        for key, value in raw.items():
            entry = spec.BY_KEY.get(key)
            if entry is None:
                continue
            try:
                self._values[key] = entry.clean(value)
            except (TypeError, ValueError) as error:
                _log.warning("Ignored a bad setting: %s", error)

    def get(self, key: str) -> Any:
        with self._lock:
            return self._values.get(key, spec.BY_KEY[key].default)

    def set(self, key: str, value: Any) -> Any:
        """Validate, store and announce one change. Returns the stored value."""
        value = spec.BY_KEY[key].clean(value)
        with self._lock:
            if value == self.get(key):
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
