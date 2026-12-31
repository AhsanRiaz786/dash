"""Lists in menus: the highlight glides, and the chosen row always stays in sight."""
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from dash_app.ui import shell

ROW = 40
LIST = f"""import QtQuick
import Dash
ListView {{
    width: 300; height: {ROW * 5}; focus: true; clip: true; model: 40
    highlightFollowsCurrentItem: false; highlight: RowGlow {{ objectName: "glow" }}
    delegate: Item {{ width: 300; height: {ROW} }}
}}"""


@pytest.fixture
def rows(tmp_path):
    app = QApplication.instance() or QApplication([])
    view = QQuickView()
    view.engine().addImportPath(str(shell.QML))
    (tmp_path / "Rows.qml").write_text(LIST, encoding="utf-8")
    view.setSource(QUrl.fromLocalFile(str(tmp_path / "Rows.qml")))
    assert not view.errors(), [error.toString() for error in view.errors()]
    view.show()
    QTest.qWait(150)
    yield view, view.rootObject()
    view.close()
    view.deleteLater()
    app.processEvents()


def press(view, key, times):
    for _ in range(times):
        QTest.keyClick(view, key)
    QTest.qWait(700)


@pytest.mark.parametrize("down, up", [(12, 0), (39, 0), (39, 30)])
def test_the_row_chosen_with_the_keys_stays_in_sight(rows, down, up):
    view, items = rows
    press(view, Qt.Key.Key_Down, down)
    press(view, Qt.Key.Key_Up, up)
    at = items.property("currentIndex")
    assert at == down - up
    top = at * ROW - items.property("contentY")
    assert 0 <= top <= ROW * 4


def test_the_highlight_ends_exactly_on_the_chosen_row(rows):
    view, items = rows
    press(view, Qt.Key.Key_Down, 7)
    glow = next(item for item in items.property("contentItem").childItems() if item.objectName() == "glow")
    assert (glow.y(), glow.height()) == (7 * ROW, ROW)
