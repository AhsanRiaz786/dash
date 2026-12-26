"""Compile the interface's shaders for every graphics system Dash runs on.

Run it on Windows after changing a .vert or .frag file in dash_app/ui/qml. It needs the "qsb"
tool, which comes with: pip install PySide6-Addons

For Windows the shaders are stored ready to run. Otherwise the first glow of a new voice would
be compiled at that very moment, and the window would stand still for half a second. The tool
looks for a program called "fxc" to do that. The same compiler is part of Windows, so this
script puts a small "fxc" in its way that calls it.
"""

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "dash_app/ui/qml"


def fxc() -> None:
    """What "fxc /E main /T ps_5_0 /Fo result source" does."""
    words = sys.argv[1:]
    after = {word.lower(): following for word, following in zip(words, words[1:])}
    source = Path(words[-1]).read_bytes()
    code, errors = ctypes.c_void_p(), ctypes.c_void_p()
    compiler = ctypes.WinDLL("d3dcompiler_47")
    failed = compiler.D3DCompile(source, ctypes.c_size_t(len(source)), None, None, None, after["/e"].encode(), after["/t"].encode(), 0, 0, ctypes.byref(code), ctypes.byref(errors))

    def inside(blob: ctypes.c_void_p) -> bytes:
        table = ctypes.cast(ctypes.cast(blob, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        where = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(table[3])(blob)
        size = ctypes.WINFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p)(table[4])(blob)
        return ctypes.string_at(where, size)

    if failed or not code:
        sys.exit(inside(errors).decode(errors="replace") if errors else f"The shader compiler failed ({failed}).")
    Path(after["/fo"]).write_bytes(inside(code))


def main() -> None:
    tool = shutil.which("qsb") or shutil.which("pyside6-qsb")
    if not tool:
        sys.exit("The qsb tool is missing. Install it with: pip install PySide6-Addons")
    if sys.platform != "win32":
        sys.exit("Run this on Windows, so that the shaders for Windows are stored ready to run.")
    from pip._vendor.distlib.scripts import ScriptMaker

    with tempfile.TemporaryDirectory(prefix="dash-shaders-") as folder:
        maker = ScriptMaker(None, folder)
        maker.variants = {""}
        maker.make("fxc = build_shaders:fxc")
        env = {**os.environ, "PATH": folder + os.pathsep + os.environ["PATH"], "PYTHONPATH": str(Path(__file__).parent)}
        for source in sorted([*FOLDER.rglob("*.vert"), *FOLDER.rglob("*.frag")]):
            # A vertex shader inside a scene needs the batchable form.
            extra = ["-b"] if source.suffix == ".vert" else []
            subprocess.run([tool, *extra, "--glsl", "100 es,120,150", "--hlsl", "50", "-c", "--msl", "12",
                            "-o", f"{source}.qsb", str(source)], check=True, env=env)
            print(source.name)


if __name__ == "__main__":
    main()
