"""Settings and keys, as the interface sees them."""

from __future__ import annotations

import contextlib
import threading
from pathlib import Path
from typing import Any, Dict

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtQml import QQmlPropertyMap

from dash_app.core import envimport, keys, log, spec
from dash_app.core.address import here, host, site
from dash_app.core.companies import ADDED, COMPANIES
from dash_app.core.settings import Settings
from dash_app.engine import prompts, providers, stt, vocabulary
from dash_app.engine.answers import key_goes_along, model_of, private, saved_key, stays_here
from dash_app.ui.bridge.base import Bridge, problem

_log = log.get("prefs")
_NO_WRITERS = ("tts", "image", "audio", "live", "embed", "transcribe", "whisper", "moderation", "robotics", "computer-use", "veo", "imagen")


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

    @Property("QVariant", constant=True)
    def room(self) -> Dict[str, int]:
        """How much of what the person wrote Dash can use."""
        return {"text": prompts.MOST_OWN, "words": vocabulary.MOST_OWN}

    @Slot(str, "QVariant", result=bool)
    def set(self, key: str, value: Any) -> bool:
        """False when nothing was changed, because Dash cannot use this value."""
        before = self._settings.get(key)
        try:
            after = self._settings.set(key, value)
        except (TypeError, ValueError) as error:
            _log.info("A value was not taken: %s", error)
            return False
        if after != before and key.endswith(".url") and key not in ("ollama.url", "other.url"):
            with contextlib.suppress(keys.KeyStoreError):
                key_goes_along(self._settings, key)
        return True

    @Slot(result=bool)
    def forget(self) -> bool:
        """Delete what the person wrote about themselves. False when it is still in the file."""
        for key in ("notes.name", "profile.about", "profile.goal", "profile.uses", "audio.words", "app.habits", "app.sent_away"):
            self._settings.set(key, "")
        return not self._settings.unsaved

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
        self._owner = ""  # the server that the saved key of the other provider belongs to
        self._models: Dict[str, list] = {}
        self._listing: set = set()  # whose models are being asked for
        self._testing = ""
        self._asked: Dict[str, int] = {}  # how often each key was checked
        self._line, self._removed = threading.Lock(), 0  # how often a key was removed
        self._preview = None
        if keys.unread():
            # The window is there first. Otherwise a question of the system would stand in front of nothing.
            self._hints = dict.fromkeys(keys.NAMES, "")
            self.run(lambda: keys.get("groq"), lambda _key: self._refresh(), lambda _error: self._refresh())
        else:
            self._refresh()

    def _refresh(self) -> None:
        for name in keys.NAMES:
            try:
                self._hints[name] = keys.hint(name) if name == "other" or saved_key(self._settings, name) else ""
            except keys.KeyStoreError:
                self._hints[name] = ""
        try:
            self._owner = keys.owner("other")
        except keys.KeyStoreError:
            self._owner = ""
        self.changed.emit()

    @Property("QVariant", notify=changed)
    def hints(self) -> dict:
        return {**self._hints, "other": "" if self.elsewhere else self._hints["other"]}

    @Property(str, notify=changed)
    def elsewhere(self) -> str:
        """The server that the saved key of the other provider belongs to, when it is not this one."""
        if not self._hints["other"] or self._owner == site(self._settings.get("other.url")):
            return ""
        return host(self._owner) or "another server"

    @Property("QVariant", notify=changed)
    def models(self) -> dict:
        return dict(self._models)

    @Property("QVariant", notify=changed)
    def able(self) -> list:
        """Who could answer right now: the ones with a key, a server or a model of their own."""
        get = self._settings.get
        there = {**self._hints, "groq": self._hints.get("groq") or self._hints.get("groq_backup"),
                 "ollama": get("ollama.works"), "other": get("other.model")}
        return [name for name in spec.PROVIDERS if there.get(name) or name == get("provider") and self.ready]

    @Property("QVariant", constant=True)
    def companies(self) -> list:
        """Everybody whose key Dash can take, with what a person needs to know to get one."""
        return [{"id": name, "label": one.label, "note": one.note, "free": one.free}
                for name, one in COMPANIES.items()]

    @Slot(str, result=str)
    def model(self, name: str) -> str:
        """The model of this provider that writes the answers."""
        return self._settings.get("gemini.fast_model") if name == "gemini" else model_of(self._settings, name)

    @Slot(str, str, result=str)
    def called(self, name: str, model: str) -> str:
        """A model's own name, or the last part of its technical one."""
        known = {one[0]: one[1] for one in COMPANIES[name].models} if name in COMPANIES else {}
        return known.get(model) or model.split("/")[-1].removesuffix(":latest")

    @Slot(str, result="QVariant")
    def choices(self, name: str) -> list:
        """The models to choose from: the one in use, then the best known, then the rest. Only those that write answers."""
        now, listed = self.model(name), self._models.get(name, [])
        notes = {one[0]: one[2] for one in COMPANIES[name].models} if name in COMPANIES else {}
        # A well known one that the provider does not list any more is gone.
        best = [one for one in notes if not listed or one in listed or name == "openrouter"]
        found = dict.fromkeys([*([now] if now else []), *best, *listed])
        return [{"id": one, "label": self.called(name, one), "note": notes.get(one, "")} for one in found
                if one == now or one != f"{now}:latest" and not any(word in one.lower() for word in _NO_WRITERS)]

    @Slot(str)
    def look_up(self, name: str) -> None:
        """Ask a provider that is set up for its models, without a word when that fails: the one in use still shows."""
        if name in self._listing or self._models.get(name) or name not in self.able:
            return
        self._listing.add(name)
        address = self._settings.get(f"{name}.url")

        def work() -> list:
            key = "" if name == "ollama" else saved_key(self._settings, name) or (
                saved_key(self._settings, "groq_backup") if name == "groq" else "")
            return providers.models(name, address, key)

        def ended(found: Any) -> None:
            self._listing.discard(name)
            if not isinstance(found, Exception) and address == self._settings.get(f"{name}.url"):
                self._models[name] = found
                self.changed.emit()

        self.run(work, ended, ended)

    @Slot(str, str)
    def use(self, name: str, model: str = "") -> None:
        """From the question box: who answers from now on, and with which model."""
        if name not in spec.PROVIDERS:
            return
        chosen = {"provider": name}
        if name in ADDED and not self._settings.get(f"{name}.model"):
            chosen[f"{name}.model"] = COMPANIES[name].model
        if model:
            chosen[f"{name}.model"] = model
            if name == "gemini":  # one choice counts for typed and spoken questions
                chosen["gemini.fast_model"] = model
        self._settings.update(chosen)

    @Property(str, notify=changed)
    def testing(self) -> str:
        return self._testing

    @Property(bool, notify=changed)
    def ready(self) -> bool:
        """True when Dash has a way to answer."""
        first, get = self._settings.get("provider"), self._settings.get
        if first == "ollama":
            return bool(get("ollama.works"))
        if first == "other" and get("other.model"):
            return True
        # With a server of the person's own the other keys do not count, because nobody else is asked.
        return any(self._hints.get(name) for name in keys.NAMES if name.split("_")[0] == first
                   or not self.alone and name.split("_")[0] in COMPANIES and (name not in ADDED or get(f"{name}.model")))

    @Property(bool, notify=changed)
    def private(self) -> bool:
        """Questions stay on a computer of the person's own."""
        return private(self._settings)

    @Property(bool, notify=changed)
    def alone(self) -> bool:
        """Nobody else is ever asked when the first choice fails."""
        return stays_here(self._settings)

    @Property(bool, notify=changed)
    def cloud(self) -> bool:
        """The model that was chosen in Ollama runs on servers of Ollama."""
        return self._settings.get("provider") == "ollama" and providers.in_cloud(self._settings.get("ollama.model"))

    @Property(bool, notify=changed)
    def local(self) -> bool:
        """Ollama answers on this very computer."""
        return self._settings.get("provider") == "ollama" and here(self._settings.get("ollama.url")) and not self.cloud

    @Property(bool, notify=changed)
    def stt_ready(self) -> bool:
        """True when the selected speech engine can start listening right now."""
        return stt.stt_ready(self._settings)

    @Property(bool, notify=changed)
    def stt_private(self) -> bool:
        """True only when speech audio stays on this computer or the user's network."""
        return stt.stt_private(self._settings)

    @Property(bool, notify=changed)
    def stt_cloud(self) -> bool:
        """True when speech transcription uses a cloud or custom server instead of local Whisper."""
        return not stt.stt_needs_local_models(self._settings)

    @Property(str, notify=changed)
    def stt_label(self) -> str:
        """Short display name for the active speech engine."""
        return stt.SHORT_NAMES.get(self._settings.get("stt.provider"), "This computer")

    @Property(bool, notify=changed)
    def stt_turns(self) -> bool:
        """The service can tell when somebody is done speaking."""
        return stt.knows_turns(self._settings)

    @Property("QVariant", notify=changed)
    def stt_models(self) -> dict:
        """Curated model options for each cloud speech provider."""
        return dict(stt.CURATED_MODELS)

    @Property("QVariant", notify=changed)
    def reserves(self) -> list:
        """The companies that get the question when the first choice fails."""
        first = self._settings.get("provider")
        if self.alone or not self._settings.get("provider.fallback"):
            return []
        names = {**{name: one.label for name, one in COMPANIES.items()}, "gemini": "Google", "other": "the provider you added"}
        return [names[name] for name in names if name != first and self.hints.get(name)
                and (name in ("groq", "gemini") or self._settings.get(f"{name}.model"))]

    @Slot(str, str)
    def check(self, name: str, value: str) -> None:
        """Ask the provider which models this key can use, then save it if it works."""
        value = value.strip()
        provider = name.split("_")[0]
        self._testing = name
        self._asked[name] = turn = self._asked.get(name, 0) + 1  # a newer check of the same key counts instead
        self.changed.emit()
        removed, address = self._removed, self._settings.get(f"{provider}.url")

        def work() -> list:
            key = value or (saved_key(self._settings, name) if name in keys.NAMES else "")
            if provider in stt.DEDICATED_KEY_PROVIDERS and provider not in COMPANIES:
                found = stt.test_key(provider, address, key)
            else:
                found = providers.models(provider, address, key)
            if name in keys.NAMES and value:
                with self._line:
                    if removed == self._removed and turn == self._asked[name]:  # otherwise it has to stay away
                        keys.put(name, value, site(address))
            return found

        def worked(found: list) -> None:
            if turn != self._asked[name]:
                return
            self._testing = ""
            if removed != self._removed:
                self._refresh()
                return
            self._models[provider] = found
            if provider == "ollama":
                self._settings.set("ollama.works", True)
            if provider in ("other", "ollama") and found:
                chosen = self._settings.get(f"{provider}.model")
                near = [one for one in found if provider != "ollama" or not providers.in_cloud(one)]
                # A model on somebody's servers is only ever the choice of the person.
                if chosen not in found and f"{chosen}:latest" not in found and near:
                    self._settings.set(f"{provider}.model", near[0])
            if provider in ADDED and provider != "openai" and not self._settings.get(f"{provider}.model"):
                best = COMPANIES[provider].model
                self._settings.set(f"{provider}.model", best if best in found or not found or provider == "openrouter" else found[0])
            self._refresh()
            self.tested.emit(name, True, {"models": found})

        def failed(error: Exception) -> None:
            if turn != self._asked[name]:
                return
            self._testing = ""
            if provider == "ollama":
                self._settings.set("ollama.works", False)
            self.changed.emit()
            self.tested.emit(name, False, problem(error))

        self.run(work, worked, failed)

    @Slot(str, result=bool)
    def remove(self, name: str) -> bool:
        """False when the computer refused, so that nobody believes the key is gone."""
        try:
            with self._line:
                self._removed += 1
                keys.remove(name)
            return True
        except keys.KeyStoreError as error:
            _log.warning("A key could not be removed: %s", error)
            return False
        finally:
            self._refresh()

    @Slot(result=bool)
    def forget_all(self) -> bool:
        return all([self.remove(name) for name in keys.NAMES])

    @Slot(QUrl, result="QVariant")
    def preview_env(self, url: QUrl) -> dict:
        """Read a settings file someone chose. Nothing is saved until `apply_env`."""
        import sys

        try:
            self._preview = envimport.read(Path(url.toLocalFile()), sys.platform == "win32")
        except (OSError, UnicodeDecodeError):
            self._preview = None
            return {"ok": False}
        notes = self._preview.notes
        if providers.in_cloud(self._preview.settings.get("ollama.model", "")):
            notes.append(f"{self._preview.settings.pop('ollama.model')} runs on the servers of Ollama, so it was left out. "
                         "You can choose it under AI account.")
        notes += [f"Your saved {label} would be replaced by the one in this file."
                  for name, label in (("groq", "Groq key"), ("groq_backup", "second Groq key"), ("gemini", "Google key"))
                  if name in self._preview.keys and self._hints.get(name)]
        return {"ok": True, "keys": len(self._preview.keys),
                "settings": len(self._preview.settings), "notes": list(notes),
                "left_out": list(self._preview.left_out)}

    @Slot(result=bool)
    def apply_env(self) -> bool:
        """False when the computer did not take the keys. The settings are in either way."""
        preview, self._preview = self._preview, None
        try:
            if preview is not None:
                envimport.apply(preview, self._settings)
            return True
        except keys.KeyStoreError as error:
            _log.warning("The old keys could not be saved: %s", error)
            return False
        finally:
            self._refresh()
