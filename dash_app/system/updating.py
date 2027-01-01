"""Puts a new Dash in the place of this one, after this one has closed."""

from __future__ import annotations

import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, Optional

from dash_app.core import log

_log = log.get("updates")

# Waits for Dash to be gone, then swaps the two. When the new one can't go in, the old one comes back,
# and a note tells it to ask for a download by hand. Whoever pressed Update now always gets a Dash again.
_SWAP = """
n=0
while kill -0 "$1" 2>/dev/null; do n=$((n+1)); [ $n -gt 300 ] && exit 1; sleep 0.1; done
rm -rf "$4"
if mv "$2" "$4"; then
  if mv "$3" "$2"; then rm -rf "$4"; else rm -rf "$2"; mv "$4" "$2"; : > "$6"; fi
else
  : > "$6"
fi
[ "$5" = 1 ] && open "$2"
exit 0
"""


def bundle() -> Optional[Path]:
    """Dash.app, when this copy runs out of one."""
    place = Path(sys.executable).resolve()
    return next((one for one in place.parents if one.suffix == ".app"), None)


def possible() -> bool:
    """Whether this copy can replace itself: it was installed, and its folder may be written to."""
    if not getattr(sys, "frozen", False):
        return False
    if sys.platform.startswith("linux"):
        return False
    if sys.platform == "win32":
        home = Path(sys.executable).parent
        return (home / "unins000.exe").exists() and _writable(home)
    app = bundle()
    # Opened out of the disk image, or from Downloads, where macOS runs a copy that can't be changed.
    return bool(app) and "AppTranslocation" not in app.parts and app.parts[1] != "Volumes" and _writable(app.parent)


def _writable(folder: Path) -> bool:
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def unpack(image: Path, version: str) -> Path:
    """Mac: takes the app out of its disk image, and looks whether it is whole."""
    stage = image.parent / "ready"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir()
    with tempfile.TemporaryDirectory() as place:
        subprocess.run(["hdiutil", "attach", str(image), "-mountpoint", place, "-nobrowse", "-readonly", "-quiet"],
                       check=True, timeout=120)
        try:
            subprocess.run(["ditto", f"{place}/Dash.app", str(stage / "Dash.app")], check=True, timeout=180)
        finally:
            subprocess.run(["hdiutil", "detach", place, "-force", "-quiet"], check=False, timeout=60)
    app = stage / "Dash.app"
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True, timeout=120,
                   capture_output=True)
    with open(app / "Contents/Info.plist", "rb") as handle:
        if plistlib.load(handle)["CFBundleShortVersionString"] != version:
            raise ValueError("another version")
    return app


def swap(new: Path, old: Path, again: bool, pid: int = 0) -> "subprocess.Popen[bytes]":
    """Mac: `new` takes the place of `old` once Dash has closed."""
    return subprocess.Popen(
        ["/bin/sh", "-c", _SWAP, "dash-update", str(pid or os.getpid()), str(old), str(new),
         str(new.parent / "before.app"), "1" if again else "0", str(new.parent.parent / "stuck")],
        start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        cwd="/", env=_clean())


def install(file: Path, again: bool) -> None:
    """The last thing Dash does. `again` opens the new one afterwards."""
    _log.info("Installing %s", file.name)
    if sys.platform == "darwin":
        old = bundle()
        assert old
        swap(file, old, again)
        return
    import ctypes

    ctypes.windll.kernel32.SetDllDirectoryW(None)  # the installer must not find our own files first
    look = ["/SILENT", "/relaunch=1"] if again else ["/VERYSILENT"]
    subprocess.Popen([str(file), *look, "/SUPPRESSMSGBOXES", "/NORESTART"], close_fds=True, env=_clean(),
                     cwd=str(file.parent), creationflags=subprocess.DETACHED_PROCESS)


def _clean() -> Dict[str, str]:
    """Without what the packed app told itself."""
    return {name: value for name, value in os.environ.items() if not name.startswith("_PYI")}
