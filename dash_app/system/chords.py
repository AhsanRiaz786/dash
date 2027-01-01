"""Keyboard shortcuts as text ("Ctrl+Alt+G"), and how each system writes them."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Dict, FrozenSet, Optional

MODIFIERS = ("Ctrl", "Alt", "Shift", "Cmd")
_ALIASES = {"control": "Ctrl", "ctrl": "Ctrl", "alt": "Alt", "option": "Alt", "shift": "Shift",
            "cmd": "Cmd", "command": "Cmd", "win": "Cmd", "meta": "Cmd", "super": "Cmd"}
_MAC_SIGNS = {"Ctrl": "⌃", "Alt": "⌥", "Shift": "⇧", "Cmd": "⌘",
              "Left": "←", "Right": "→", "Up": "↑", "Down": "↓"}
_XDG_MODS = {"Ctrl": "CTRL", "Alt": "ALT", "Shift": "SHIFT", "Cmd": "LOGO"}
_NAMED = {name.lower(): name for name in (
    "Left", "Right", "Up", "Down", "Space", "Enter", "Tab", "Home", "End", "PageUp", "PageDown",
    *(f"F{number}" for number in range(1, 13)))}

_FUNCTION = {f"F{number}" for number in range(1, 13)}
WINDOWS_CODES: Dict[str, int] = {
    **{chr(code): code for code in range(ord("A"), ord("Z") + 1)},
    **{chr(code): code for code in range(ord("0"), ord("9") + 1)},
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
    "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28, "Space": 0x20, "Enter": 0x0D,
    "Tab": 0x09, "Home": 0x24, "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
}
MAC_CODES: Dict[str, int] = {
    "A": 0, "S": 1, "D": 2, "F": 3, "H": 4, "G": 5, "Z": 6, "X": 7, "C": 8, "V": 9, "B": 11,
    "Q": 12, "W": 13, "E": 14, "R": 15, "Y": 16, "T": 17, "1": 18, "2": 19, "3": 20, "4": 21,
    "6": 22, "5": 23, "=": 24, "9": 25, "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "O": 31,
    "U": 32, "[": 33, "I": 34, "P": 35, "Enter": 36, "L": 37, "J": 38, "'": 39, "K": 40,
    ";": 41, "\\": 42, ",": 43, "/": 44, "N": 45, "M": 46, ".": 47, "Tab": 48, "Space": 49,
    "`": 50, "Left": 123, "Right": 124, "Down": 125, "Up": 126, "Home": 115, "End": 119,
    "PageUp": 116, "PageDown": 121, "F1": 122, "F2": 120, "F3": 99, "F4": 118, "F5": 96,
    "F6": 97, "F7": 98, "F8": 100, "F9": 101, "F10": 109, "F11": 103, "F12": 111,
}
LINUX_KEYSYMS: Dict[str, int] = {
    **{chr(code): ord(chr(code).lower()) for code in range(ord("A"), ord("Z") + 1)},
    **{chr(code): code for code in range(ord("0"), ord("9") + 1)},
    **{f"F{n}": 0xFFBD + n for n in range(1, 13)},
    "Left": 0xFF51, "Up": 0xFF52, "Right": 0xFF53, "Down": 0xFF54, "Space": 0x0020,
    "Enter": 0xFF0D, "Tab": 0xFF09, "Home": 0xFF50, "End": 0xFF57, "PageUp": 0xFF55,
    "PageDown": 0xFF56,
    ";": 0x003B, "=": 0x003D, ",": 0x002C, "-": 0x002D, ".": 0x002E, "/": 0x002F,
    "`": 0x0060, "[": 0x005B, "\\": 0x005C, "]": 0x005D, "'": 0x0027,
}
XDG_KEYS: Dict[str, str] = {
    **{chr(code): chr(code).lower() for code in range(ord("A"), ord("Z") + 1)},
    **{chr(code): chr(code) for code in range(ord("0"), ord("9") + 1)},
    **{f"F{n}": f"F{n}" for n in range(1, 13)},
    "Left": "Left", "Up": "Up", "Right": "Right", "Down": "Down", "Space": "space",
    "Enter": "Return", "Tab": "Tab", "Home": "Home", "End": "End", "PageUp": "Prior",
    "PageDown": "Next",
    ";": "semicolon", "=": "equal", ",": "comma", "-": "minus", ".": "period", "/": "slash",
    "`": "grave", "[": "bracketleft", "\\": "backslash", "]": "bracketright", "'": "apostrophe",
}


@dataclass(frozen=True)
class Chord:
    modifiers: FrozenSet[str]
    key: str

    def __str__(self) -> str:
        return "+".join([m for m in MODIFIERS if m in self.modifiers] + [self.key])


def parse(text: str) -> Optional[Chord]:
    """None when the text is not a usable shortcut.

    Two modifiers are required, or one with a function key. Anything shorter, such as Ctrl+C or
    Alt+Tab, already belongs to the system or to other apps, and Dash would take it from them.
    """
    modifiers, key = set(), ""
    for part in (piece.strip() for piece in text.split("+")):
        if part.lower() in _ALIASES:
            modifiers.add(_ALIASES[part.lower()])
        elif key:
            return None
        else:
            key = _NAMED.get(part.lower(), part.upper())
    if key not in WINDOWS_CODES or not modifiers - {"Shift"}:
        return None
    if len(modifiers) < 2 and (key not in _FUNCTION or (key, *modifiers) == ("F4", "Alt")):
        return None
    return Chord(frozenset(modifiers), key)


def xdg_trigger(chord: Chord) -> str:
    """Format a chord for the XDG GlobalShortcuts portal preferred_trigger field."""
    parts = [_XDG_MODS[m] for m in MODIFIERS if m in chord.modifiers]
    return "+".join([*parts, XDG_KEYS[chord.key]])


def pretty(text: str) -> str:
    """How this computer shows a shortcut: ⌘⇧G on a Mac, Alt+Super+L on Linux, Ctrl+Alt+G on Windows."""
    chord = parse(text)
    if chord is None:
        return ""
    if sys.platform == "darwin":
        return "".join(_MAC_SIGNS.get(part, part) for part in str(chord).split("+"))
    if sys.platform.startswith("linux"):
        return "+".join("Super" if part == "Cmd" else part for part in str(chord).split("+"))
    return str(chord)
