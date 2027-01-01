"""The small card that shows while Dash opens. The first start after installing takes longest."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QApplication, QSplashScreen

from dash_app.ui import icons

_WIDE, _HIGH = 320, 176


def card(app: QApplication) -> QSplashScreen:
    """Show the card at once and hand it back, so it can leave when the window is there."""
    screen = app.primaryScreen()
    scale = screen.devicePixelRatio() if screen else 1.0
    picture = QPixmap(round(_WIDE * scale), round(_HIGH * scale))
    picture.setDevicePixelRatio(scale)
    picture.fill(Qt.GlobalColor.transparent)
    paint = QPainter(picture)
    paint.setRenderHint(QPainter.RenderHint.Antialiasing)
    ground = QRadialGradient(QPointF(_WIDE / 2, _HIGH * 0.42), _WIDE * 0.62)
    for at, colour in ((0, "#FFF3E8"), (0.4, "#FFDDC2"), (0.72, "#FFC6A0"), (1, "#FFB585")):
        ground.setColorAt(at, QColor(colour))
    paint.setPen(Qt.PenStyle.NoPen)
    paint.setBrush(ground)
    paint.drawRoundedRect(QRectF(0, 0, _WIDE, _HIGH), 28, 28)
    font = QFont("Google Sans Flex 36pt")
    font.setPixelSize(56)
    font.setWeight(QFont.Weight.DemiBold)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, -0.6)
    paint.setFont(font)
    paint.setPen(QColor("#2B130A"))
    paint.drawText(QRectF(0, 18, _WIDE, 70), Qt.AlignmentFlag.AlignCenter, "Dash")
    # The mascot at the start of its trail. The window goes on from here.
    paint.setPen(Qt.PenStyle.NoPen)
    paint.setBrush(QColor(255, 255, 255, 140))
    paint.drawRoundedRect(QRectF(66, 124, 188, 10), 5, 5)
    trail = QLinearGradient(66, 0, 104, 0)
    trail.setColorAt(0, QColor("#FF8F57"))
    trail.setColorAt(1, QColor("#FF5D1C"))
    paint.setBrush(trail)
    paint.drawRoundedRect(QRectF(66, 124, 38, 10), 5, 5)
    paint.drawImage(QRectF(70, 100, 58, 58), icons.logo(232))
    paint.end()
    splash = QSplashScreen(picture)
    splash.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    splash.show()
    app.processEvents()
    return splash
