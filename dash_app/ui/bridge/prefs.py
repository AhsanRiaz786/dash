"""Settings and keys, as the interface sees them."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtQml import QQmlPropertyMap

from dash_app.core import envimport, keys, spec
from dash_app.core.settings import Settings
from dash_app.engine import providers
from dash_app.ui.bridge.base import Bridge, problem


class Prefs(QObject):
    """`v` holds every value with dots written as underscores, ready for bindings."""

    changed = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._settings = settings
        self._values = QQmlPropertyMap.create(self)
        for key in spec.BY_KEY:
            self._values.insert(key.replace(".", "_"), settings.get(key))
        settings.on_change(self._follow)

    def _follow(self, key: str, value: Any) -> None:
        self._values.insert(key.replace(".", "_"), value)
        self.changed.emit(key)

    @Property(QObject, constant=True)
    def v(self) -> QObject:
        return self._values

    @Slot(str, "QVariant")
    def set(self, key: str, value: Any) -> None:
        self._settings.set(key, value)

    @Slot(str)
    def reset(self, prefix: str) -> None:
        self._settings.reset(prefix)

    @Slot(str, result="QVariant")
    def limits(self, key: str) -> Dict[str, Any]:
        item = spec.BY_KEY[key]
        return {"low": item.low, "high": item.high, "default": item.default}


class Keys(Bridge):
    """Never hands a saved key back; only its last four characters."""

    changed = Signal()
    tested = Signal(str, bool, "QVariant")
    imported = Signal("QVariant")

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._settings = settings
        self._hints: Dict[str, str] = {}
        self._models: Dict[str, list] = {}
        self._testing = ""
        self._preview = None
        self._refresh()

    def _refresh(self) -> None:
        for name in keys.NAMES:
            try:
                self._hints[name] = keys.hint(name)
            except keys.KeyStoreError:
                self._hints[name] = ""
        self.changed.emit()

    @Property("QVariant", notify=changed)
    def hints(self) -> dict:
        return dict(self._hints)

    @Property("QVariant", notify=changed)
    def models(self) -> dict:
        return dict(self._models)

    @Property(str, notify=changed)
    def testing(self) -> str:
        return self._testing

    @Property(bool, notify=changed)
    def ready(self) -> bool:
        """True when Dash has a way to answer."""
        first = self._settings.get("provider")
        if first == "ollama":  # questions stay on this computer, so other keys do not count
            return bool(self._settings.get("ollama.works"))
        return first == "other" and bool(self._settings.get("other.model")) \
            or any(self._hints.get(name) for name in ("groq", "groq_backup", "gemini"))

    @Slot(str, str)
    def check(self, name: str, value: str) -> None:
        """Ask the provider which models this key can use, then save it if it works."""
        value = value.strip()
        provider = name.split("_")[0]
        if name in keys.NAMES and not value:
            value = keys.get(name)
        self._testing = name
        self.changed.emit()

        def work() -> list:
            found = providers.models(provider, self._settings.get(f"{provider}.url"), value)
            if name in keys.NAMES and value:
                keys.put(name, value)
            return found

        def worked(found: list) -> None:
            self._testing = ""
            self._models[provider] = found
            if provider == "ollama":
                self._settings.set("ollama.works", True)
            if provider in ("other", "ollama") and found:
                chosen = self._settings.get(f"{provider}.model")
                if chosen not in found and f"{chosen}:latest" not in found:
                    self._settings.set(f"{provider}.model", found[0])
            self._refresh()
            self.tested.emit(name, True, {"models": found})

        def failed(error: Exception) -> None:
            self._testing = ""
            if provider == "ollama":
                self._settings.set("ollama.works", False)
            self.changed.emit()
            self.tested.emit(name, False, problem(error))

        self.run(work, worked, failed)

    @Slot(str)
    def remove(self, name: str) -> None:
        keys.remove(name)
        self._refresh()

    @Slot()
    def forget_all(self) -> None:
        for name in keys.NAMES:
            keys.remove(name)
        self._refresh()

    @Slot(QUrl, result="QVariant")
    def preview_env(self, url: QUrl) -> dict:
        """Read a settings file someone chose. Nothing is saved until `apply_env`."""
        import sys

        try:
            self._preview = envimport.read(Path(url.toLocalFile()), sys.platform == "win32")
        except (OSError, UnicodeDecodeError):
            self._preview = None
            return {"ok": False}
        return {"ok": True, "keys": len(self._preview.keys),
                "settings": len(self._preview.settings), "notes": list(self._preview.notes)}

    @Slot()
    def apply_env(self) -> None:
        if self._preview is not None:
            envimport.apply(self._preview, self._settings)
            self._preview = None
            self._refresh()
