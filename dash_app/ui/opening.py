"""The small card that shows while Dash opens. The first start after installing takes longest."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen

from dash_app.ui import icons

_WIDE, _HIGH = 260, 92


def card(app: QApplication) -> QSplashScreen:
    """Show the card at once and hand it back, so it can leave when the window is there."""
    scale = app.primaryScreen().devicePixelRatio()
    picture = QPixmap(round(_WIDE * scale), round(_HIGH * scale))
    picture.setDevicePixelRatio(scale)
    picture.fill(Qt.GlobalColor.transparent)
    paint = QPainter(picture)
    paint.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint.setBrush(QColor("#17120F"))
    paint.setPen(QColor("#362F2B"))
    paint.drawRoundedRect(QRectF(0.5, 0.5, _WIDE - 1, _HIGH - 1), 20, 20)
    paint.drawImage(QRectF(26, 26, 40, 40), icons.logo(160, "#F5F2F0", "#FF6A2B"))
    font = QFont("Inter Tight")
    font.setPixelSize(16)
    font.setWeight(QFont.Weight.Medium)
    paint.setFont(font)
    paint.setPen(QColor("#F5F2F0"))
    paint.drawText(QRectF(82, 0, _WIDE - 100, _HIGH), Qt.AlignmentFlag.AlignVCenter, "Opening Dash")
    paint.end()
    splash = QSplashScreen(picture)
    splash.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    splash.show()
    app.processEvents()
    return splash
