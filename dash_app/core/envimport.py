"""Bring an old `.env` file into the app, only when the user picks one.

Keys go to the credential store and settings to the settings file. The `.env`
file itself is read once and never changed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from dash_app.core import address, keys, log, spec
from dash_app.core.settings import Settings
from dash_app.system import chords

_KEYS = {
    "GROQ_API_KEY": "groq",
    "GROQ_API_KEY_FALLBACK": "groq_backup",
    "GEMINI_API_KEY": "gemini",
}
# How a key looks: letters and digits in one long run, or the way its company begins it.
_KEY = re.compile(r"(?=[A-Za-z]*\d)[A-Za-z0-9]{20}|^(?:sk|gsk|pk|rk|key)[-_]\w|^AIza")
_SYSTEM_AUDIO = ("system", "systemaudio", "screencapturekit", "sck")
_MICROPHONE = ("", "default", "mic", "microphone", "none")
# Models the providers have since switched off; the current default replaces them.
_RETIRED = ("llama-3.3-70b-versatile", "llama-3.1-8b-instant", "gemini-2.5-flash",
            "gemini-2.5-pro", "meta-llama/llama-4-scout-17b-16e-instruct")


@dataclass
class Preview:
    """What an import would change, so it can be shown before it happens."""
    settings: Dict[str, Any] = field(default_factory=dict)
    keys: Dict[str, str] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)
    left_out: List[str] = field(default_factory=list)  # servers somewhere else, which only a person may add

    @property
    def empty(self) -> bool:
        return not self.settings and not self.keys


def _parse(text: str) -> Dict[str, str]:
    values = {}
    for line in text.splitlines():
        match = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if not match:
            continue
        name, value = match.groups()
        value = value.strip()
        if value[:1] in ("'", '"') and value.endswith(value[0]) and len(value) > 1:
            value = value[1:-1]
        else:
            value = re.sub(r"\s+#.*$", "", value)
        values[name] = value.strip()
    return values


def chord_from_env(chord: str) -> str:
    """'<cmd>+<shift>+g' becomes 'Cmd+Shift+G'."""
    parts = [part.strip().strip("<>") for part in chord.split("+") if part.strip()]
    return "+".join(part.capitalize() if len(part) > 1 else part.upper() for part in parts)


def read(path: Path, windows: bool) -> Preview:
    """Work out what the file would change, without changing anything."""
    preview = Preview()
    for name, value in _parse(path.read_text(encoding="utf-8-sig")).items():
        if name in _KEYS:
            if value and not value.startswith("your_"):
                preview.keys[_KEYS[name]] = value
        elif _KEY.search(value) or log.redact(value) != value:
            preview.notes.append(f"{name} looks like a key, so it was skipped.")
        elif name == "CLUTCH_INPUT_DEVICE":
            preview.settings.update(_audio_source(value))
        elif name in spec.BY_ENV and value:
            entry = spec.BY_ENV[name]
            if value in _RETIRED:
                preview.notes.append(f"{value} has been retired, so Dash will use {entry.default}.")
                continue
            if entry.key.startswith("hotkey.") and isinstance(entry.default, str):
                value = chord_from_env(value)
                if windows and "Cmd" in value:
                    continue  # the Windows key belongs to the system
                if chords.parse(value) is None:
                    preview.notes.append(f"{value} belongs to other apps, so Dash keeps {entry.default}.")
                    continue
            try:
                cleaned = entry.clean(value)
            except ValueError:
                preview.notes.append(f"{name} had a value Dash does not know, so it was skipped.")
                continue
            if entry.key.endswith(".url") and not address.here(cleaned):
                host = address.host(cleaned)
                preview.left_out.append(host)
                preview.notes.append(f"The server {host} was left out, because it would hear your questions. "
                                     "If it is yours, add it under AI account.")
                continue
            if cleaned != entry.default:
                preview.settings[entry.key] = cleaned
    return preview


def _audio_source(value: str) -> Dict[str, Any]:
    if value.lower() in _SYSTEM_AUDIO:
        return {"audio.source": "system"}
    if value.lower() in _MICROPHONE:
        return {"audio.source": "mic"}
    return {"audio.source": "device", "audio.device": value}


def apply(preview: Preview, settings: Settings) -> None:
    """The settings first, because the computer may refuse the keys."""
    settings.update(preview.settings)
    for name, value in preview.keys.items():
        keys.put(name, value)
