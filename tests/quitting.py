"""Opens the real Dash on a clipboard of its own, copies something and quits. For test_quitting.py, Windows only.

    python tests/quitting.py hold picture     looks at that clipboard after Dash has gone
    python tests/quitting.py run picture      Dash itself

Every process here enters a window station of its own first, so the person's clipboard is never touched.
"""

import ctypes
import json
import os
import subprocess
import sys
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]
user = ctypes.WinDLL("user32", use_last_error=True)


def station_name() -> str:
    user.GetProcessWindowStation.restype = w.HANDLE
    text = ctypes.create_unicode_buffer(200)
    user.GetUserObjectInformationW(w.HANDLE(user.GetProcessWindowStation()), 2, text, 400, None)
    return text.value


def leave_the_screen() -> None:
    """A window station has a clipboard, windows and shortcuts of its own."""
    user.CreateWindowStationW.restype = user.CreateDesktopW.restype = w.HANDLE
    user.CreateWindowStationW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p]
    user.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
    user.SetProcessWindowStation.argtypes = user.SetThreadDesktop.argtypes = [w.HANDLE]
    station = user.CreateWindowStationW(None, 0, 0x37F, None)
    desk = user.SetProcessWindowStation(station) and user.CreateDesktopW("quiet", None, None, 0, 0x1FF, None)
    if not desk or not user.SetThreadDesktop(desk) or station_name().lower() == "winsta0":
        sys.exit("no place of its own")


def hold(mode: str) -> None:
    locked = not user.OpenClipboard(None)  # while the screen is locked, Windows keeps every clipboard shut
    if not locked:
        user.CloseClipboard()
    child = subprocess.run([sys.executable, __file__, "run", mode], capture_output=True, text=True, timeout=60)
    kinds, kind = [], 0
    if user.OpenClipboard(None):
        while kind := user.EnumClipboardFormats(kind):
            kinds.append(kind)
        user.CloseClipboard()
    said = [line for line in child.stdout.splitlines() if line.startswith("{")]
    print(json.dumps({"code": child.returncode, "left": kinds, "locked": locked, "errors": child.stderr[-1500:],
                      **(json.loads(said[-1]) if said else {})}))


def open_ports() -> list:
    """What this process listens on, as Windows knows it."""
    table = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
    mine = [line.split() for line in table.splitlines() if line.split()[-1:] == [str(os.getpid())]]
    return [parts[1] for parts in mine if parts[0] == "UDP" or "LISTENING" in parts]


def run(mode: str) -> int:
    from throwaway import throwaway
    with throwaway("quit") as home:
        os.environ["DASH_HOME"] = str(home)
        return dash(mode)


def dash(mode: str) -> int:
    import keyring
    from conftest import MemoryKeyring
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QGuiApplication, QImage

    from dash_app.core import keys
    from dash_app.core.settings import Settings
    from dash_app.ui import shell
    from dash_app.ui.bridge import desk

    keyring.set_keyring(MemoryKeyring())
    keys.use_native_store = lambda: None
    values = Settings()
    values.update({"app.welcomed": True, "app.guided": True, "app.seen_edition": "speaking"})
    values.flush()
    desk.desktop.press_copy = lambda: None  # no program is there that could copy
    really = shell._open

    def opened(app, hidden):
        this, clipboard, heard = really(app, hidden), QGuiApplication.clipboard(), []

        def begin() -> None:
            picture = QImage(400, 300, QImage.Format.Format_RGB32)
            picture.fill(0xFF6A2B)
            clipboard.setImage(picture)
            if mode == "words":  # the shortcut for selected text borrows the clipboard and puts the picture back
                this.desk.selected.disconnect()
                this.desk.selected.connect(heard.append)
                count = iter([1, 2])
                desk.desktop.clipboard_number = lambda: next(count, 2)
                this.desk.read_selection()
                clipboard.setText("The selected words")

        def end() -> None:
            print(json.dumps({"platform": app.platformName(), "heard": heard, "ports": open_ports(),
                              "picture": list(clipboard.image().size().toTuple())}), flush=True)
            this.quit()

        QTimer.singleShot(900, begin)
        QTimer.singleShot(2300, end)
        return this

    shell._open = opened
    sys.argv = sys.argv[:1]
    return shell.main()


if __name__ == "__main__":
    leave_the_screen()
    what, how = sys.argv[1:3]
    sys.exit(hold(how) if what == "hold" else run(how))
