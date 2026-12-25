"""Draws the icon set in any colour at any size, always sharp."""

from __future__ import annotations

import json

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

from dash_app.core import paths
from dash_app.ui import puff

_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="{colour}">{shape}</svg>'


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
    """Addresses look like image://icon/check/0e1b1f, with /chosen or /solid behind them."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._shapes = _load()

    def requestImage(self, address: str, size: QSize, wanted: QSize) -> QImage:
        name, colour, *look = address.split("/")
        side = wanted.width() if wanted.width() > 0 else 24
        icon = self._shapes.get(name, {"line": "", "area": ""})
        shape = f'<path d="{icon["line"]}"/>'
        if "chosen" in look:
            shape += f'<path d="{icon["area"]}" fill-opacity="0.22"/>'
        elif "solid" in look:
            shape = f'<path d="{icon.get("solid", icon["line"])}"/>'
        return draw(_SVG.format(shape=shape, colour=f"#{colour[-6:]}"), QSize(side, side))


class PuffProvider(QQuickImageProvider):
    """The pieces of the puff, like image://puff/heart."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, name: str, _size: QSize, wanted: QSize) -> QImage:
        side = wanted.width() if wanted.width() > 0 else 256
        return draw(puff.layer(name), QSize(side, side))


class ShotProvider(QQuickImageProvider):
    """The screen picture behind the area picker."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.image = QImage()

    def requestImage(self, _address: str, _size: QSize, _wanted: QSize) -> QImage:
        return self.image


def logo(size: int, ink: str, bar: str, plate: str = "") -> QImage:
    """The mark: a dash that opens into a voice and closes again."""
    parts = [(0.6, 4.6, 3.0), (6.5, 3.0, 9.0), (10.5, 3.0, 17.0), (14.5, 3.0, 9.0),
             (18.8, 4.6, 3.0)]
    shapes = "".join(
        f'<rect x="{x}" y="{12 - tall / 2:.2f}" width="{wide}" height="{tall}" rx="1.5" '
        f'fill="{bar if number == 2 else ink}"/>' for number, (x, wide, tall) in enumerate(parts))
    if plate:
        shapes = (f'<rect width="24" height="24" rx="5.6" fill="{plate}"/>'
                  f'<g transform="translate(12 12) scale(.74) translate(-12 -12)">{shapes}</g>')
    return draw(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{shapes}</svg>',
                QSize(size, size))
