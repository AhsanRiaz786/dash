"""Temporary folders that are really gone afterwards."""

from __future__ import annotations

import logging
import os
import shutil
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def _runs(process: int) -> bool:
    if sys.platform != "win32":
        try:
            os.kill(process, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            pass
        return True
    import ctypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, process)  # may ask only for its state
    if not handle:
        return ctypes.get_last_error() == 5  # refused, so it is there
    code = ctypes.c_ulong()
    kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
    kernel.CloseHandle(ctypes.c_void_p(handle))
    return code.value == 259


def remove(folder: Path) -> bool:
    """Delete a folder. A file that somebody just let go of may need a moment."""
    logging.shutdown()  # lets go of the log file in it
    for _ in range(20):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return True
        time.sleep(0.1)
    return False


def sweep(kind: str) -> None:
    """Clear what a run left behind that was stopped by force. Its number is in the name."""
    for old in Path(tempfile.gettempdir()).glob(f"dash-{kind}-*-*"):
        process = old.name.split("-")[2]
        if process.isdigit() and not _runs(int(process)):
            shutil.rmtree(old, ignore_errors=True)


@contextmanager
def throwaway(kind: str) -> Iterator[Path]:
    """A folder for one run. It goes when the block ends, also with an error."""
    sweep(kind)
    folder = Path(tempfile.mkdtemp(prefix=f"dash-{kind}-{os.getpid()}-"))
    try:
        yield folder
    finally:
        remove(folder)
