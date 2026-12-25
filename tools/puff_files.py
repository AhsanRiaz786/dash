"""Hands the puff's drawing to the website, so the app and the site show the same one."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dash_app.ui import puff

if __name__ == "__main__":
    lines = ["// Made by tools/puff_files.py from the drawing in dash_app/ui/puff.py."]
    lines += [f"export const {name.upper().replace('-', '_')} = {json.dumps(path)}"
              for name, (path, _colour) in puff.SHAPES.items()]
    (ROOT / "website/components/puff-shapes.ts").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    # A tab shows it at 16 pixels, so it gets the drawing with the fewest pieces.
    (ROOT / "website/app/icon.svg").write_text(puff.mark(16) + "\n", encoding="utf-8", newline="\n")
