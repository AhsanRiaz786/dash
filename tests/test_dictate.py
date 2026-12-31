"""Speaking into other apps, the tag on the edge of the screen and the frame around it."""

from __future__ import annotations

import time

import numpy as np
import pytest

from dash_app.engine import stt
from dash_app.engine.errors import AnswerError
from dash_app.engine.take import Take
from test_interface import app, open_dash, spin  # noqa: F401


class Mic:
    label, steady = "Microphone", False

    def __init__(self) -> None:
        self.on_block, self.stops = None, 0

    def start(self, on_block) -> None:
        self.on_block = on_block
        on_block(np.full(512, 0.2, np.float32))

    def stop(self) -> None:
        self.stops += 1


class Line:
    """A speech service that writes along."""

    def __init__(self, ends: str = "at the end", breaks: bool = False) -> None:
        self.ends, self.breaks, self.stopped, self.names = ends, breaks, 0, []

    def start(self, tell) -> None:
        self.tell = tell

    def feed(self, _block) -> None:
        pass

    def expect(self, names) -> None:
        self.names.append(list(names))

    def flush(self) -> None:
        self.tell(stt.TranscriptEvent("error") if self.breaks else stt.TranscriptEvent("final", self.ends))

    def stop(self) -> None:
        self.stopped += 1


class Room:
    """As much of a session as a recording needs."""

    def __init__(self, line=None) -> None:
        self.line, self.written, self.known = line, [], ["Aldona"]

    def service(self):
        return self.line

    def names(self):
        return list(self.known)

    def write_down(self, audio) -> str:
        self.written.append(len(audio))
        return "from the recording" if len(audio) else ""


def test_words_that_came_along_are_used_and_the_recording_only_when_they_broke_off():
    line, mic = Line(), Mic()
    room = Room(line)
    take = Take(room)
    assert take.start(mic, lambda _level: None) and take.writes_along
    line.tell(stt.TranscriptEvent("final", "First half,"))
    line.tell(stt.TranscriptEvent("interim", "second"))
    assert take.words == "First half, second"
    assert take.finish() == "First half, at the end" and not room.written
    assert mic.stops and line.stopped == 1 and not take.on and not take.writes_along
    line.tell(stt.TranscriptEvent("final", "much too late"))
    assert "late" not in take.words

    broken = Room(Line(breaks=True))
    take = Take(broken)
    take.start(Mic(), lambda _level: None)
    assert take.finish() == "from the recording" and broken.written == [512]


def test_a_service_that_does_not_open_leaves_the_recording(monkeypatch):
    line = Line()
    monkeypatch.setattr(line, "start", lambda _tell: (_ for _ in ()).throw(AnswerError("offline", "No line.", "")))
    room = Room(line)
    take = Take(room)
    assert take.start(Mic(), lambda _level: None) and not take.writes_along
    assert take.finish() == "from the recording"


def test_nothing_stays_open_when_the_microphone_fails_or_nobody_waits():
    class Dead(Mic):
        def start(self, _on_block) -> None:
            raise RuntimeError("unplugged")

    line = Line()
    take = Take(Room(line))
    with pytest.raises(RuntimeError):
        take.start(Dead(), lambda _level: None)
    assert line.stopped == 1 and not take.on
    assert take.start(Mic(), lambda _level: None, wanted=lambda: False) is False and not take.on


def test_names_found_later_reach_the_service_once():
    line = Line()
    take = Take(Room(line))
    take.start(Mic(), lambda _level: None)
    take.expect(["Aldona"])
    take.expect(["Aldona", "Kestrel"])
    take.expect(["Aldona", "Kestrel"])
    assert line.names == [["Aldona", "Kestrel"]]
    take.drop()


@pytest.fixture
def dash(open_dash, app, monkeypatch):  # noqa: F811
    from dash_app.ui.bridge import coach, dictate
    for module in (coach, dictate):
        monkeypatch.setattr(module, "trouble", lambda _settings: None)
    dash = open_dash({"app.welcomed": True, "app.seen_edition": "smooth"})
    dash.pasted = []
    monkeypatch.setattr("dash_app.system.desktop.press_paste", lambda: dash.pasted.append(1))
    monkeypatch.setattr("dash_app.system.desktop.permissions", lambda: {})
    dash.dictate.make_microphone = Mic
    monkeypatch.setattr(dash.session, "service", lambda: None)
    monkeypatch.setattr(dash.session, "write_down", lambda audio: "Move it to Friday.")
    return dash


def frame(app):  # noqa: F811
    return next((w for w in app.topLevelWindows() if w.objectName() == "frame" and w.isVisible()), None)


def test_the_shortcut_starts_it_and_writes_into_the_app_in_front(dash, app):  # noqa: F811
    clipboard = app.clipboard()
    clipboard.setText("copied before")
    dash._pressed("dictate")
    assert spin(app, lambda: dash.dictate.phase == "recording")
    assert spin(app, lambda: frame(app) is not None)
    dash._pressed("dictate")
    assert spin(app, lambda: dash.dictate.phase == "typed")
    assert clipboard.text() == "Move it to Friday. " and dash.dictate.last == "Move it to Friday."
    assert spin(app, lambda: dash.pasted == [1])
    assert spin(app, lambda: clipboard.text() == "copied before", 3)
    assert spin(app, lambda: frame(app) is None)
    dash.dictate._forget()
    assert dash.dictate.phase == "off" and dash.dictate.last == ""


def test_something_newer_on_the_clipboard_is_left_alone(dash, app, monkeypatch):  # noqa: F811
    numbers = iter([1, 2])
    monkeypatch.setattr("dash_app.system.desktop.clipboard_number", lambda: next(numbers, 2))
    app.clipboard().setText("old")
    dash.desk.write_out("said")
    app.clipboard().setText("newer")
    spin(app, lambda: False, 1.3)
    assert app.clipboard().text() == "newer"


def test_without_the_permission_the_text_waits_on_the_clipboard(dash, app, monkeypatch):  # noqa: F811
    told = []
    dash.desk.notice.connect(lambda text, _icon: told.append(text))
    monkeypatch.setattr("dash_app.system.desktop.permissions", lambda: {"accessibility": False})
    dash.desk.write_out("said")
    assert app.clipboard().text() == "said" and not dash.pasted and "Accessibility" in told[0]


def test_cancelled_words_go_nowhere_and_silence_is_said(dash, app, monkeypatch):  # noqa: F811
    told = []
    dash.dictate.told.connect(lambda text, _icon: told.append(text))
    dash.dictate.toggle()
    assert spin(app, lambda: dash.dictate.phase == "recording")
    dash.dictate.cancel()
    assert dash.dictate.phase == "off" and spin(app, lambda: not dash.dictate._take.on)
    monkeypatch.setattr(dash.session, "write_down", lambda _audio: "")
    dash.dictate.toggle()
    assert spin(app, lambda: dash.dictate.phase == "recording")
    dash.dictate.finish()
    assert spin(app, lambda: bool(told)) and dash.dictate.phase == "off" and not dash.pasted


def test_the_tag_falls_to_the_nearest_edge_and_stays_there(dash, app):  # noqa: F811
    from PySide6.QtCore import QMetaObject, QPointF
    from PySide6.QtGui import QWindow

    dash.settings.set("app.reduce_motion", False)
    tag = dash.window.findChild(QWindow, "tag")
    assert spin(app, tag.isVisible) and spin(app, lambda: not tag.property("flying"), 5)
    area = app.primaryScreen().availableGeometry()
    assert abs(tag.geometry().center().x() - area.center().x()) <= 2
    tag.setProperty("centre", QPointF(area.right() - 260, area.top() + area.height() * 0.4))
    tag.setProperty("speed", QPointF(300, 0))
    QMetaObject.invokeMethod(tag, "let_go")
    lefts = []
    end = time.monotonic() + 6
    while tag.property("flying") and time.monotonic() < end:
        app.processEvents()
        lefts.append(tag.geometry().center().x())
        time.sleep(0.003)
    assert dash.settings.get("tag.side") == "right" and 0.3 < dash.settings.get("tag.at") < 0.5
    back = max(max(lefts[:i + 1]) - left for i, left in enumerate(lefts))
    assert max(lefts) < area.right() and back > 8, "it bounces off the edge"

    dash.settings.set("app.reduce_motion", True)
    tag.setProperty("centre", QPointF(area.left() + 90, area.center().y()))
    tag.setProperty("speed", QPointF(0, 0))
    QMetaObject.invokeMethod(tag, "let_go")
    assert dash.settings.get("tag.side") == "left" and not tag.property("flying")


@pytest.mark.parametrize("side, thin, opened", [("right", (9, 46), (44, 124)), ("bottom", (46, 9), (132, 44))])
def test_a_bar_is_a_thin_line_that_opens_along_its_edge(dash, app, side, thin, opened):  # noqa: F811
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QWindow
    from PySide6.QtQuick import QQuickItem
    from PySide6.QtTest import QTest

    tag = dash.window.findChild(QWindow, "tag")
    assert spin(app, tag.isVisible) and spin(app, lambda: not tag.property("flying"), 5)
    for key, value in {"app.reduce_motion": True, "tag.side": side, "tag.shape": "bar"}.items():
        dash.settings.set(key, value)
    body, name = tag.findChild(QQuickItem, "body"), tag.findChild(QQuickItem, "name")

    def size():
        return round(body.width()), round(body.height())

    assert spin(app, lambda: tag.isVisible() and size() == thin)
    QTest.mouseMove(tag, QPoint(tag.width() // 2, tag.height() // 2))
    assert spin(app, lambda: size() == opened)
    speak = tag.findChild(QQuickItem, "speak")
    there = speak.mapToScene(speak.boundingRect().center()).toPoint()
    QTest.mouseMove(tag, there)
    assert spin(app, name.isVisible)
    assert tag.mask().boundingRect().contains(name.mapRectToScene(name.boundingRect()).toRect()), "its name is not cut off"
    QTest.mouseClick(tag, Qt.LeftButton, Qt.NoModifier, there)
    assert spin(app, lambda: dash.dictate.phase == "recording")
    dash.dictate.cancel()
    QTest.mouseMove(tag, QPoint(2, 2))
    assert spin(app, lambda: size() == thin, 3) and not name.isVisible()


def test_the_tag_and_the_frame_can_be_switched_off(dash, app):  # noqa: F811
    from PySide6.QtGui import QWindow

    tag = dash.window.findChild(QWindow, "tag")
    assert spin(app, tag.isVisible)
    dash.settings.set("tag.on", False)
    dash.settings.set("frame.on", False)
    assert spin(app, lambda: not tag.isVisible())
    dash.dictate.toggle()
    assert spin(app, lambda: dash.dictate.phase == "recording")
    assert spin(app, tag.isVisible), "its buttons are needed while somebody speaks"
    assert frame(app) is None
    dash.dictate.cancel()
    assert spin(app, lambda: not tag.isVisible())


def test_every_window_on_the_screen_follows_the_choice_whether_others_see_it(dash, app, monkeypatch):  # noqa: F811
    from PySide6.QtGui import QWindow

    asked = {}
    monkeypatch.setattr("dash_app.system.desktop.prepare_overlay", lambda ident, shown: asked.update({ident: shown}) or True)
    tag = dash.window.findChild(QWindow, "tag")
    dash.dictate.toggle()
    assert spin(app, lambda: frame(app) is not None)
    dash.settings.set("overlay.in_capture", False)
    assert spin(app, lambda: asked.get(int(tag.winId())) is False and asked.get(int(frame(app).winId())) is False)
    dash.dictate.cancel()


def test_a_recording_does_not_make_dash_forget_the_question_before(dash, app):  # noqa: F811
    coach = dash.coach
    coach.make_microphone = Mic
    first = coach.question["text"]
    coach.draft("Half an answer")
    coach.next()
    assert coach.question["text"] != first
    coach.record()
    assert spin(app, lambda: coach.phase == "recording")
    coach.drop()
    coach.back()
    assert coach.question["text"] == first and coach.answer == "Half an answer"
