"""Draws the icon set in any colour at any size, always sharp."""

from __future__ import annotations

import json

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

from dash_app.core import paths

_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{fill}" '
        'stroke="{colour}" stroke-width="{width}" stroke-linecap="round" '
        'stroke-linejoin="round">{shape}</svg>')


def _load() -> dict:
    return json.loads(paths.asset("icons.json").read_text(encoding="utf-8"))


def draw(svg: str, size: QSize) -> QImage:
    image = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return image


class IconProvider(QQuickImageProvider):
    """Addresses look like image://icon/check/0e1b1f/1.75 with an optional /fill."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._shapes = _load()

    def requestImage(self, address: str, size: QSize, wanted: QSize) -> QImage:
        name, colour, width, *fill = address.split("/")
        side = wanted.width() if wanted.width() > 0 else 24
        colour = f"#{colour[-6:]}"
        return draw(_SVG.format(shape=self._shapes.get(name, ""), colour=colour, width=width,
                                fill=colour if fill else "none"), QSize(side, side))


class ShotProvider(QQuickImageProvider):
    """The screen picture behind the area picker."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.image = QImage()

    def requestImage(self, _address: str, _size: QSize, _wanted: QSize) -> QImage:
        return self.image


def logo(size: int, ink: str, bar: str, plate: str = "") -> QImage:
    """The mark: a dash that opens into a voice and closes again."""
    parts = [(1.5, 5.0, 2.2), (7.9, 2.2, 8.0), (10.9, 2.2, 15.0), (13.9, 2.2, 8.0),
             (17.5, 5.0, 2.2)]
    shapes = "".join(
        f'<rect x="{x}" y="{12 - tall / 2:.2f}" width="{wide}" height="{tall}" rx="1.1" '
        f'fill="{bar if number == 2 else ink}"/>' for number, (x, wide, tall) in enumerate(parts))
    if plate:
        shapes = (f'<rect width="24" height="24" rx="5.6" fill="{plate}"/>'
                  f'<g transform="translate(12 12) scale(.78) translate(-12 -12)">{shapes}</g>')
    return draw(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{shapes}</svg>',
                QSize(size, size))
