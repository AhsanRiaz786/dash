"""Draw the app icons from the logo: build/dash.ico (Windows), build/dash.icns (macOS), and hicolor PNGs (Linux)."""

import os
import struct
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QGuiApplication, QImage, QPainter

from dash_app.ui.icons import logo

PLATE = "#17120F"


def png(side: int, inset: float = 0.0, plate: str = "") -> bytes:
    """One picture. macOS icons stand on a plate with some air around it."""
    inner = round(side * (1 - 2 * inset))
    image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    painter = QPainter(image)
    painter.drawImage((side - inner) // 2, (side - inner) // 2, logo(inner, plate=plate))
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


def ico(target: Path) -> None:
    pictures = [(side, png(side)) for side in (16, 20, 24, 32, 40, 48, 64, 128, 256)]
    head, offset = struct.pack("<HHH", 0, 1, len(pictures)), 6 + 16 * len(pictures)
    for side, data in pictures:
        head += struct.pack("<BBBBHHII", side % 256, side % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    target.write_bytes(head + b"".join(data for _side, data in pictures))


def icns(target: Path) -> None:
    kinds = {b"ic11": 32, b"ic12": 64, b"ic07": 128, b"ic13": 256, b"ic08": 256,
             b"ic14": 512, b"ic09": 512, b"ic10": 1024}
    body = b""
    for kind, side in kinds.items():
        data = png(side, 0.09, PLATE)
        body += kind + struct.pack(">I", len(data) + 8) + data
    target.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


if __name__ == "__main__":
    app = QGuiApplication([])
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    ico(out / "dash.ico")
    icns(out / "dash.icns")
    (out / "dash.png").write_bytes(png(1024))
    for size in (16, 32, 48, 64, 128, 256, 512):
        folder = out / "icons" / f"{size}x{size}" / "apps"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "io.github.m-faizananwar.dash.png").write_bytes(png(size))
    print("Icons drawn in", out)
