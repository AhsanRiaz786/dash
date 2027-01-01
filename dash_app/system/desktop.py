"""The computer Dash runs on.

`windows.py`, `mac.py` and `linux.py` hold the same functions; this file picks one, and makes
sure a question the system does not answer never stops Dash.
"""

from __future__ import annotations

import sys
from typing import Dict, Optional

from dash_app.core import log

MAC, WINDOWS = sys.platform == "darwin", sys.platform == "win32"
LINUX = sys.platform.startswith("linux")

if MAC:
    from dash_app.system import mac as here
elif LINUX:
    from dash_app.system import linux as here
else:
    from dash_app.system import windows as here

_log = log.get("desktop")
KEY_STORE, TRAY_PLACE, MICROPHONE_FIX = here.KEY_STORE, here.TRAY_PLACE, here.MICROPHONE_FIX


def _careful(function, instead):
    def run(*values):
        try:
            return function(*values)
        except Exception:
            _log.exception("%s did not work", function.__name__)
            return instead
    return run


prepare_app = _careful(here.prepare_app, None)
reduce_motion = _careful(here.reduce_motion, False)
clipboard_number = _careful(here.clipboard_number, 0)
press_copy = _careful(here.press_copy, None)
press_paste = _careful(here.press_paste, None)
default_sound = _careful(here.default_sound, "")
play = _careful(here.play, None)
tint_title_bar = _careful(here.tint_title_bar, None)
ask_permission = _careful(here.ask_permission, None)
prepare_overlay = _careful(here.prepare_overlay, None)
_starts_at_sign_in = _careful(here.starts_at_sign_in, None)
_permissions = _careful(here.permissions, None)
microphone_users = _careful(here.microphone_users, None)  # None when the system does not say
window_titles = _careful(here.window_titles, [])
see_through = _careful(here.see_through, True)


def permissions() -> Dict[str, bool]:
    """What the person still has to allow. Empty when the system asks for nothing."""
    found = _permissions()
    return {"screen": False, "accessibility": False, "microphone": True} if found is None else found


def starts_at_sign_in() -> Optional[bool]:
    return _starts_at_sign_in()


def start_at_sign_in(wanted: bool) -> Optional[bool]:
    """Turn it on or off and return what the system says afterwards."""
    _careful(here.start_at_sign_in, None)(wanted)
    return starts_at_sign_in()
