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
    """The pieces of the puff, like image://puff/heart, and the whole of it as image://puff/mark.

    A colour behind the name, like image://puff/small/fff4ec, gives only the outline in that colour."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, name: str, _size: QSize, wanted: QSize) -> QImage:
        side = wanted.width() if wanted.width() > 0 else 256
        name, _, colour = name.partition("/")
        return logo(side) if name == "mark" else draw(puff.layer(name, colour and f"#{colour}"), QSize(side, side))


class ShotProvider(QQuickImageProvider):
    """The screen picture behind the area picker."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.image = QImage()

    def requestImage(self, _address: str, _size: QSize, _wanted: QSize) -> QImage:
        return self.image


def logo(size: int, down: str = puff.HOT, heart: str = puff.CREAM, plate: str = "") -> QImage:
    """The mark: Dash's puff, by itself or on a rounded plate."""
    if not plate:
        return draw(puff.mark(size, down=down, heart=heart), QSize(size, size))
    image = draw(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                 f'<rect width="24" height="24" rx="5.6" fill="{plate}"/></svg>', QSize(size, size))
    inner = round(size * 0.84)
    painter = QPainter(image)
    painter.drawImage((size - inner) // 2, (size - inner) // 2, logo(inner, down, heart))
    painter.end()
    return image


def outline(size: int) -> QImage:
    """The mark in one colour, with the eyes cut out. The menu bar of a Mac colours it."""
    image = draw(puff.mark(20, down="#000000", heart="#000000", eyes="#000000"), QSize(size, size))
    painter = QPainter(image)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    painter.drawImage(0, 0, draw(puff.mark(20, down="none", heart="none", eyes="#000000"),
                                 QSize(size, size)))
    painter.end()
    return image
