"""API keys, kept in the operating system's credential store.

Windows Credential Manager, the macOS Keychain, or the Linux Secret Service
(GNOME Keyring / KWallet) holds the values. They are never written to the
settings file, the log or the database.

They are read once and then remembered while Dash runs. A Mac may ask the person
before it hands one over, so there all of them lie in a single entry: one question,
not one for every key and every page that wants to know about it.
"""

from __future__ import annotations

import json
import os
import sys
import threading
from typing import Dict, Optional, Tuple

import keyring
from keyring.errors import PasswordDeleteError

import dash_app
from dash_app.core import log

NAMES = ("groq", "groq_backup", "gemini", "elevenlabs", "deepgram", "assemblyai",
         "openai", "mistral", "claude", "openrouter", "deepseek", "opencode", "cohere", "commandcode", "other")


LONGEST = 1200  # what Windows keeps in one entry
TOGETHER = "all"  # the entry that holds every key on a Mac
NOT_THERE = -25300  # what a Mac says when it has no such entry
PATIENCE = 120  # seconds that Linux waits for the password of the key store

_line = threading.RLock()
_held: Optional[Dict[str, Tuple[str, str]]] = None  # what was read: the key, and the server it is for
_refusal: Optional["KeyStoreError"] = None          # the person said no, so nobody asks again by itself
_place: tuple = ()                                  # where it was read from


class KeyStoreError(RuntimeError):
    """The credential store refused. `message` and `fix` are shown as they are."""

    kind = "keys"

    def __init__(self, message: str, fix: str = "") -> None:
        super().__init__(message)
        if not fix:
            fix = ("Unlock or install GNOME Keyring or KWallet, then try again."
                   if sys.platform.startswith("linux") else "Restart your computer, then try again.")
        self.message, self.fix = message, fix


def _service() -> str:
    return os.environ.get("DASH_KEY_SERVICE", "Dash")


def use_native_store() -> None:
    """Pick the platform store directly; a packaged app cannot discover plugins."""
    if sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring
        keyring.set_keyring(WinVaultKeyring())
    elif sys.platform == "darwin":
        from keyring.backends.macOS import Keyring
        keyring.set_keyring(Keyring())
    elif sys.platform.startswith("linux"):
        try:
            from keyring.backends.SecretService import Keyring
            keyring.set_keyring(Keyring())
        except Exception as error:
            log.get("keys").warning("Could not select Linux Secret Service keyring: %s", error)


def together() -> bool:
    return sys.platform == "darwin"


def asks() -> bool:
    """A Mac may ask before it hands a key over, and Linux for the password of a locked key store."""
    return together() or sys.platform.startswith("linux")


def afresh() -> None:
    """Forget what was read, so that the next look goes to the store again."""
    global _held, _refusal
    with _line:
        _held = _refusal = None


def unread() -> bool:
    """The next look may bring up a question of the system, so it should not happen in front of the person."""
    return asks() and _held is None and _refusal is None


def _all() -> Dict[str, Tuple[str, str]]:
    global _held, _refusal, _place
    with _line:
        place = (keyring.get_keyring(), _service())
        if not _place or place[0] is not _place[0] or place[1] != _place[1]:
            _place = place
            afresh()
        if _refusal is not None:
            raise _refusal
        if _held is None:
            try:
                _held = _read_together() if together() else _read_each()
            except Exception as error:  # Windows raises its own kind, next to the ones of keyring
                if not asks():  # nobody is asked here, so it can be tried every time
                    raise KeyStoreError("Your computer did not let Dash read your keys.") from error
                _refusal = (KeyStoreError("Your Mac did not let Dash read your keys.", "Open Dash again and press Always Allow.")
                            if together() else
                            KeyStoreError("Your computer did not let Dash read your keys.",
                                          "Unlock or install GNOME Keyring or KWallet, then open Dash again."))
                raise _refusal from error
            for value, _site in _held.values():
                log.hide(value)
        return _held


def _unlocked() -> bool:
    """Linux: opens the key store. The desktop asks for its password when it is locked, as after signing in by itself.
    False when there is none yet, so that nobody has to make one before there is a key to keep."""
    from contextlib import closing

    import secretstorage

    with closing(secretstorage.dbus_init()) as bus:
        try:
            store = secretstorage.Collection(bus)
        except secretstorage.exceptions.ItemNotFoundException:
            return False
        if store.is_locked() and store.unlock(timeout=PATIENCE):
            raise OSError("the key store stayed locked")
        return True


def _read_each() -> Dict[str, Tuple[str, str]]:
    found: Dict[str, Tuple[str, str]] = {}
    if type(keyring.get_keyring()).__module__.endswith(".SecretService") and not _unlocked():
        return found
    for name in NAMES:
        value, _between, site = (keyring.get_password(_service(), name) or "").strip().partition("\n")
        if value.strip():
            found[name] = (value.strip(), site.strip())
    return found


def _read_together() -> Dict[str, Tuple[str, str]]:
    raw = keyring.get_password(_service(), TOGETHER)
    if raw:
        try:
            kept = json.loads(raw)
            found = {name: (str(one[0]), str(one[1])) for name, one in kept["keys"].items() if name in NAMES}
        except (ValueError, KeyError, TypeError, IndexError, AttributeError):
            return {}  # nobody can read this any more, and it must not stand in the way of a new key
        if kept.get("by") != dash_app.__version__:
            # The entry belongs to the version that wrote it. Written once more it is this one's, and the Mac stays quiet.
            _write_together(found)
        return found
    found = _read_each()  # the test versions had an entry for each
    if found:
        _write_together(found)
        for name in found:
            try:
                _drop(name)
            except PasswordDeleteError:
                pass  # it stays behind unused, and forget() finds it again
    return found


def _write_together(found: Dict[str, Tuple[str, str]]) -> None:
    text = json.dumps({"by": dash_app.__version__, "keys": found})
    try:
        keyring.set_password(_service(), TOGETHER, text)
    except Exception:  # the old entry is already gone by now, so it has to work the second time
        keyring.set_password(_service(), TOGETHER, text)


def _drop(name: str) -> None:
    try:
        keyring.delete_password(_service(), name)
    except PasswordDeleteError as error:
        # Nothing stored and not allowed look the same, but the Mac gives a number with it.
        status = next(iter(getattr(error.__cause__, "args", ())), None)
        if status != NOT_THERE and (status is not None or keyring.get_password(_service(), name)):
            raise


def owner(name: str) -> str:
    """The server a key was saved for. It lies beside the key, where no settings file can change it."""
    return _all().get(name, ("", ""))[1]


def get(name: str) -> str:
    return _all().get(name, ("", ""))[0]


def put(name: str, value: str, site: str = "") -> None:
    if name not in NAMES:
        raise ValueError(f"Unknown key name: {name}")
    value = " ".join(value.split())
    log.hide(value)
    if not value:
        remove(name)
        return
    if len(value) + len(site) > LONGEST and sys.platform == "win32":
        raise KeyStoreError("This key is too long for Windows to keep.",
                            "Check that you copied only the key, and nothing around it.")
    with _line:
        if _refusal is not None:  # the person is doing something with a key now, so it may ask once more
            afresh()
        after = {**_all(), name: (value, site)}
        try:
            if together():
                _write_together(after)
            else:
                keyring.set_password(_service(), name, f"{value}\n{site}" if site else value)
        except Exception as error:
            afresh()
            raise KeyStoreError("Your computer did not let Dash save the key.") from error
        _keep(after)


def remove(name: str) -> None:
    with _line:
        if _refusal is not None:
            afresh()
        before = _all()
        if name not in before:
            return
        after = {one: kept for one, kept in before.items() if one != name}
        try:
            if not together():
                keyring.delete_password(_service(), name)
            elif after:
                _write_together(after)
            else:
                keyring.delete_password(_service(), TOGETHER)
        except Exception as error:
            # Something else may have removed it already. A refusal looks the same, so see if it is still there.
            afresh()
            if not isinstance(error, PasswordDeleteError) or get(name):
                raise KeyStoreError("Your computer did not let Dash remove the key.") from error
            return
        _keep(after)


def _keep(found: Dict[str, Tuple[str, str]]) -> None:
    global _held
    _held = found


def forget() -> int:
    """`Dash --forget-keys`: the uninstaller asks for this when a person wants everything gone."""
    use_native_store()
    if together():  # without reading them, so that nobody is asked for a password on the way out
        try:
            for name in (TOGETHER, *NAMES):
                _drop(name)
            return 0
        except Exception:
            return 1
        finally:
            afresh()
    left = 0
    for name in NAMES:
        try:
            remove(name)
        except KeyStoreError:
            left += 1
            if asks():
                break  # one no is enough
    return min(left, 1)


def hint(name: str) -> str:
    """A safe way to show which key is saved: only its last four characters."""
    value = get(name)
    return f"•••• {value[-4:]}" if len(value) >= 8 else ("Saved" if value else "")
