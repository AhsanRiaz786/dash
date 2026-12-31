"""Lights the pieces of the puff as if they were soft clay under a lamp.

Every piece is made of circles, so each of them is a ball with a known height. The balls melt into one
surface, and its slope says how much light a point gets. The picture is made once for a size and then only moved."""

from __future__ import annotations

from typing import Tuple

import numpy as np
from PySide6.QtCore import QSize
from PySide6.QtGui import QImage

from dash_app.ui import puff

_LAMP = np.array([-0.46, -0.62, 0.64])
_SKY = np.array([0.55, -0.35, 0.75])
# The colour in the light, by itself, and in the shade; how high the balls stand; how much they shine.
PIECES = {
    "middle": ("#FF9A5E", "#FF6526", "#C93A0C", 0.9, 0.50),
    "sides": ("#FF8F52", "#F95A1D", "#B93207", 0.9, 0.42),
    "outer": ("#FFA066", "#FF692A", "#CF3F0E", 0.95, 0.55),
    "inner": ("#FFD9BF", "#FFB893", "#EE8453", 0.8, 0.28),
    "heart": ("#FFFFFF", "#FFF4EA", "#F2C6A6", 0.55, 0.30),
}


def _rgb(colour: str) -> np.ndarray:
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32) / 255


def _soft(field: np.ndarray, reach: float) -> np.ndarray:
    """A quick blur: three boxes, one after the other."""
    size = max(1, int(reach))
    for _ in range(3):
        for _ in (0, 1):
            wide = np.cumsum(np.pad(field, ((size + 1, size), (0, 0)), mode="edge"), axis=0, dtype=np.float64)
            field = ((wide[2 * size + 1:] - wide[:-2 * size - 1]) / (2 * size + 1)).astype(np.float32).T
    return field


def shape(name: str, side: int, lift: float) -> np.ndarray:
    """How high the surface stands at each point, in units of the board."""
    line = (np.arange(side, dtype=np.float32) + 0.5) * 256 / side
    across, down = np.meshgrid(line, line)
    melt = 5.0
    total = np.zeros((side, side), dtype=np.float32)
    for x, y, r in puff.BALLS[name]:
        far = (across - x) ** 2 + (down - y) ** 2
        high = np.where(far < r * r, np.sqrt(np.maximum(r * r - far, 0)), r - np.sqrt(far))
        total += np.exp(np.clip(high / melt, -30, 30))
    return melt * np.log(np.maximum(total, 1e-12)) * lift


def light(name: str, mask: np.ndarray, over: Tuple[np.ndarray, ...] = ()) -> np.ndarray:
    """The colours of a piece. What lies on top of it throws a soft shadow."""
    side = mask.shape[0]
    unit = side / 256
    bright, own, dark, lift, gloss = PIECES[name]
    high = shape(name, side, lift)
    slope_y, slope_x = np.gradient(high, 1 / unit)
    normal = np.stack([-slope_x, -slope_y, np.ones_like(high)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    lamp, sky = _LAMP / np.linalg.norm(_LAMP), _SKY / np.linalg.norm(_SKY)
    direct = np.clip((normal @ lamp + 0.28) / 1.28, 0, 1)
    fill = np.clip(normal @ sky, 0, 1)
    hollow = np.clip((_soft(high, 7 * unit) - high) / 11, 0, 1)       # the folds between two balls stay darker
    level = np.clip(0.80 * direct + 0.26 * fill - 0.42 * hollow, 0, 1)[..., None]
    low, mid, top = _rgb(dark), _rgb(own), _rgb(bright)
    colour = np.where(level < 0.58, low + (mid - low) * (level / 0.58), mid + (top - mid) * ((level - 0.58) / 0.42))
    for cover in over:
        fallen = _soft(np.roll(cover, (int(7 * unit), int(4 * unit)), (0, 1)), 5 * unit)[..., None]
        colour = colour * (1 - 0.42 * fallen) + low * 0.42 * fallen
    half = lamp + np.array([0, 0, 1])
    half /= np.linalg.norm(half)
    shine = np.clip(normal @ half, 0, 1)
    colour = colour + (gloss * shine ** 46 + 0.16 * gloss * shine ** 9)[..., None] * (1 - colour)
    # Light that comes round the edge from behind.
    edge = np.clip(1 - normal[..., 2], 0, 1) ** 3 * np.clip(normal[..., 0] * 0.6 + normal[..., 1] * 0.7, 0, 1)
    colour = colour + (0.42 * edge)[..., None] * (_rgb("#FFC79E") - colour)
    return np.clip(colour, 0, 1)


def _mask(picture: QImage) -> np.ndarray:
    flat = picture.convertToFormat(QImage.Format.Format_Alpha8)
    return (np.frombuffer(flat.constBits(), dtype=np.uint8).reshape(flat.height(), flat.bytesPerLine())[:, :flat.width()] / 255).astype(np.float32)


def draw(name: str, side: int, flat) -> QImage:
    """A lit piece. `flat` draws the plain one, which gives the outline."""
    mask = _mask(flat(name, QSize(side, side)))
    cover = {"outer": ("inner",), "inner": ("heart",), "middle": ("outer",), "sides": ("outer", "middle")}.get(name, ())
    colour = light(name, mask, tuple(_mask(flat(one, QSize(side, side))) for one in cover))
    out = np.empty((side, side, 4), dtype=np.uint8)
    out[..., :3] = np.round(colour[..., ::-1] * mask[..., None] * 255)
    out[..., 3] = np.round(mask * 255)
    return QImage(out.tobytes(), side, side, side * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()
