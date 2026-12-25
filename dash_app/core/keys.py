"""API keys, kept in the operating system's credential store.

Windows Credential Manager or the macOS Keychain holds the values. They are
never written to the settings file, the log or the database.
"""

from __future__ import annotations

import os
import sys

import keyring
from keyring.errors import KeyringError, PasswordDeleteError

NAMES = ("groq", "groq_backup", "gemini", "other")


class KeyStoreError(RuntimeError):
    """The credential store refused to read or save a key."""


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


def get(name: str) -> str:
    try:
        return (keyring.get_password(_service(), name) or "").strip()
    except KeyringError as error:
        raise KeyStoreError("Dash could not read your keys from the system store.") from error


def put(name: str, value: str) -> None:
    if name not in NAMES:
        raise ValueError(f"Unknown key name: {name}")
    value = value.strip()
    if not value:
        remove(name)
        return
    try:
        keyring.set_password(_service(), name, value)
    except KeyringError as error:
        raise KeyStoreError("Dash could not save the key to the system store.") from error


def remove(name: str) -> None:
    try:
        keyring.delete_password(_service(), name)
    except PasswordDeleteError:
        pass  # nothing was stored
    except KeyringError as error:
        raise KeyStoreError("Dash could not remove the key from the system store.") from error


def hint(name: str) -> str:
    """A safe way to show which key is saved: only its last four characters."""
    value = get(name)
    return f"•••• {value[-4:]}" if len(value) >= 8 else ("Saved" if value else "")
