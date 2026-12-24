"""Compile the interface's shaders for every graphics system Dash runs on.

Run it after changing a file in dash_app/ui/qml/news/shaders. It needs the "qsb"
tool, which comes with: pip install PySide6-Addons
"""

import shutil
import subprocess
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "dash_app/ui/qml/news/shaders"

tool = shutil.which("qsb") or shutil.which("pyside6-qsb")
if not tool:
    sys.exit("The qsb tool is missing. Install it with: pip install PySide6-Addons")
for source in sorted([*FOLDER.glob("*.vert"), *FOLDER.glob("*.frag")]):
    # A vertex shader inside a scene needs the batchable form.
    extra = ["-b"] if source.suffix == ".vert" else []
    subprocess.run([tool, *extra, "--glsl", "100 es,120,150", "--hlsl", "50", "--msl", "12",
                    "-o", f"{source}.qsb", str(source)], check=True)
    print(source.name)
