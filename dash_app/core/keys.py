"""API keys, kept in the operating system's credential store.

Windows Credential Manager or the macOS Keychain holds the values. They are
never written to the settings file, the log or the database.
"""

from __future__ import annotations

import os
import sys

import keyring
from keyring.errors import PasswordDeleteError

from dash_app.core import log

NAMES = ("groq", "groq_backup", "gemini", "elevenlabs", "deepgram", "assemblyai",
         "openai", "mistral", "claude", "openrouter", "deepseek", "opencode", "cohere", "commandcode", "other")


LONGEST = 1200  # what Windows keeps in one entry


class KeyStoreError(RuntimeError):
    """The credential store refused. `message` and `fix` are shown as they are."""

    kind = "keys"

    def __init__(self, message: str, fix: str = "Restart your computer, then try again.") -> None:
        super().__init__(message)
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


def owner(name: str) -> str:
    """The server a key was saved for. It lies beside the key, where no settings file can change it."""
    return _saved(name)[1]


def get(name: str) -> str:
    return _saved(name)[0]


def _saved(name: str) -> tuple:
    try:
        value, _line, site = (keyring.get_password(_service(), name) or "").strip().partition("\n")
        value = value.strip()
        log.hide(value)
        return value, site.strip()
    except Exception as error:  # Windows raises its own kind, next to the ones of keyring
        raise KeyStoreError("Your computer did not let Dash read your keys.") from error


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
    try:
        keyring.set_password(_service(), name, f"{value}\n{site}" if site else value)
    except Exception as error:
        raise KeyStoreError("Your computer did not let Dash save the key.") from error


def remove(name: str) -> None:
    try:
        keyring.delete_password(_service(), name)
    except Exception as error:
        # Usually nothing was stored. A refusal looks the same, so see if the key is still there.
        if not isinstance(error, PasswordDeleteError) or get(name):
            raise KeyStoreError("Your computer did not let Dash remove the key.") from error


def forget() -> int:
    """`Dash --forget-keys`: the uninstaller asks for this when a person wants everything gone."""
    use_native_store()
    left = 0
    for name in NAMES:
        try:
            remove(name)
        except KeyStoreError:
            left += 1
    return min(left, 1)


def hint(name: str) -> str:
    """A safe way to show which key is saved: only its last four characters."""
    value = get(name)
    return f"•••• {value[-4:]}" if len(value) >= 8 else ("Saved" if value else "")
