"""Draws the icon set in any colour at any size, always sharp."""

from __future__ import annotations

import json

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

from dash_app.core import paths
from dash_app.ui import puff

_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="none" '
        'stroke-linecap="round" stroke-linejoin="round">{shape}</svg>')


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
    """Addresses look like image://icon/check/0e1b1f/ff6a2b: the name, the lines, and the second tone.

    With /solid behind it the second tone fills up, for a chosen star. With a number there is only that part."""

    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.set = _load()
        self._icons = self.set["icons"]

    def requestImage(self, address: str, _size: QSize, wanted: QSize) -> QImage:
        name, colour, second, *look = address.split("/")
        side = wanted.width() if wanted.width() > 0 else 24
        full = "solid" in look
        # Next to plain ink the second tone is a colour of its own, otherwise a lighter one of the same.
        tone = f"#{colour}" if full else f"#{second}"
        part = 1 if full or second != colour else 0.42
        line = 24 if side <= 40 else 19
        looks = {"l": f'stroke="#{colour}" stroke-width="{line}"', "d": f'fill="#{colour}"', "s": f'fill="#{colour}"',
                 "k": f'fill="#{colour}" stroke="#{colour}" stroke-width="16"',
                 "a": f'stroke="{tone}" stroke-width="{line}" opacity="{part}"', "t": f'fill="{tone}" opacity="{part}"',
                 "b": f'fill="{tone}" stroke="{tone}" stroke-width="16" opacity="{part}"'}
        only = next((int(one) for one in look if one.isdigit()), None)
        shape = "".join(f'<path d="{part[1]}" {looks[part[0]]}/>' for place, part in enumerate(self._icons.get(name, []))
                        if only is None or place == only)
        return draw(_SVG.format(shape=shape), QSize(side, side))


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
