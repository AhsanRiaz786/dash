"""Puts Dash together: engine, windows, tray and shortcuts."""

from __future__ import annotations

import contextlib
import os
import re
import sqlite3
import sys
from pathlib import Path

import shiboken6
from PySide6.QtCore import (Q_ARG, QEvent, QLockFile, QMetaObject, QObject, QRect, Qt, QTimer,
                            QUrl, qInstallMessageHandler)
from PySide6.QtGui import (QAction, QCursor, QFontDatabase, QIcon, QKeySequence, QPixmap,
                           QWindow)
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtQml import QQmlApplicationEngine, QQmlNetworkAccessManagerFactory
from PySide6.QtWidgets import QApplication, QMenu, QMenuBar, QMessageBox, QSystemTrayIcon

import dash_app
from dash_app.core import keys, log, paths, reports, store
from dash_app.core.settings import Settings, Unreadable
from dash_app.engine.embed import Embedder
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.meetings import Meetings
from dash_app.engine.session import Session
from dash_app.system import desktop
from dash_app.ui import icons, opening
from dash_app.ui.bridge.coach import Coach, SoundCheck
from dash_app.ui.bridge.calls import Calls
from dash_app.ui.bridge.desk import Desk
from dash_app.ui.bridge.dictate import Dictate
from dash_app.ui.bridge.files import Docs, Models, Past
from dash_app.ui.bridge.live import Live
from dash_app.ui.bridge.next import Next
from dash_app.ui.bridge.notes import Notes
from dash_app.ui.bridge.prefs import Keys, Prefs
from dash_app.ui.bridge.updates import Updates
from dash_app.ui.door import Door, knock

_log = log.get("shell")
QML = Path(__file__).parent / "qml"


def call(item: QObject, function: str, value: str) -> None:
    """Run a function that a QML file defines."""
    QMetaObject.invokeMethod(item, function, Q_ARG("QVariant", value))


class Nothing(QNetworkAccessManager):
    """Whatever is asked for, it hands out an empty page and asks nobody."""

    def createRequest(self, _how, _request: QNetworkRequest, _data=None) -> QNetworkReply:
        return super().createRequest(QNetworkAccessManager.Operation.GetOperation, QNetworkRequest(QUrl("data:,")))


class NoWayOut(QQmlNetworkAccessManagerFactory):
    """Nothing that is drawn may fetch anything."""

    def create(self, parent: QObject) -> QNetworkAccessManager:
        return Nothing(parent)


class Shell(QObject):
    def __init__(self, app: QApplication, hidden: bool = False, greet: bool = False) -> None:
        super().__init__()
        self.app = app
        self.settings = Settings()
        reports.install(self.settings)
        self._new_model = False
        embedder = Embedder()
        self.library, self.history = Library(embedder), History()
        self.meetings = Meetings()
        self.session = Session(self.settings, self.library, self.history, embedder, self._heard, self.meetings)
        self._icons, self._shots = icons.IconProvider(), icons.ShotProvider()

        self.prefs, self.keys = Prefs(self.settings), Keys(self.settings)
        self.models = Models(self.settings)
        self.docs, self.past = Docs(self.library, self.models), Past(
            self.history, self.session.memory)
        self.live, self.coach = Live(self.session), Coach(self.session)
        self.notes = Notes(self.meetings, self.session.notes)
        self.sound = SoundCheck(self.settings)
        self.dictate = Dictate(self.session)
        self.calls = Calls(self.settings, self.live, self.dictate)
        self.desk = Desk(self.settings, self._shots, hidden, greet)
        self.updates = Updates(self.settings)
        self.next = Next(self)

        self.engine = QQmlApplicationEngine()
        self._no_way_out = NoWayOut()
        self.engine.setNetworkAccessManagerFactory(self._no_way_out)
        self.engine.addImageProvider("icon", self._icons)
        self.engine.rootContext().setContextProperty("IconSet", self._icons.set)
        self.engine.addImageProvider("puff", icons.PuffProvider())
        self.engine.addImageProvider("shot", self._shots)
        self.engine.addImportPath(str(QML))
        context = self.engine.rootContext()
        for name in ("Prefs", "Models", "Docs", "Past", "Live", "Coach", "Dictate", "Notes", "Desk", "Updates", "Next", "Calls"):
            context.setContextProperty(name, getattr(self, name.lower()))
        context.setContextProperty("Sound", self.sound)
        context.setContextProperty("Accounts", self.keys)  # `Keys` belongs to the language
        self.engine.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
        if not self.engine.rootObjects():
            raise RuntimeError("The interface could not be loaded")
        self.window = self.engine.rootObjects()[0]
        self.overlay = self.window.findChild(QWindow, "overlay")
        self.bar = self.window.findChild(QWindow, "bar")

        self._tray()
        self._connect()
        self.desk.claim()
        self.desk.look_again()
        # Files that were busy come back by themselves as soon as they are free.
        self._mending = QTimer(self, singleShot=True, interval=4000)
        self._mending.timeout.connect(self._mend)
        self.coach.unsaved.connect(lambda _text: self._mending.start())
        if store.closed or self.coach.broken():
            self._mending.start()
        if self.settings.get("app.welcomed") and self.models.carry_on():
            QTimer.singleShot(1500, lambda: self.desk.notice.emit(
                "The speech download carries on where it stopped", "download"))
        if self.coach.own_busy:
            QTimer.singleShot(1500, lambda: self.desk.notice.emit(
                "Your own questions are busy in another program. Dash keeps trying.", "triangle-alert"))

    def _mend(self) -> None:
        """Try the busy files again, away from the window because each look can wait a second."""
        was = bool(store.closed)

        def work() -> bool:
            if store.closed:
                self.library.rejoin()
                self.history.rejoin()
                self.meetings.rejoin()
                store.closed.clear()
            return self.coach.mend()

        def done(well: bool) -> None:
            self.docs.changed.emit()
            self.desk.changed.emit()
            self.past.refresh()
            self.notes.refresh()
            self.coach.mended()
            if was:
                self.desk.notice.emit("Dash can save again. Nothing was lost.", "check")
            if not well:
                self._mending.start()

        self.desk.run(work, done, lambda _error: self._mending.start())

    def _heard(self, name: str, value) -> None:
        (self.notes if name in ("notes", "noted") else self.live).receive(name, value)

    def _connect(self) -> None:
        self.desk.pressed.connect(self._pressed)
        self.desk.selected.connect(self.live.ask_selection)
        self.desk.picture.connect(self.live.ask_image)
        self.session.look = lambda: self.live.pack(self.desk.glance(
            self.overlay.geometry() if self.overlay.isVisible() else QRect()))
        self.desk.wanted.connect(self.show)
        self.dictate.typed.connect(self.desk.write_out)
        self.dictate.told.connect(self.desk.notice.emit)
        self.updates.leave.connect(self.quit)
        self.updates.told.connect(self.desk.notice.emit)
        self.app.commitDataRequest.connect(lambda _manager: self.updates.signing_out())
        self.live.problem_changed.connect(self._explain)
        self.live.asked.connect(self.past.refresh)
        self.live.answered.connect(self.past.refresh)
        self.past.removed.connect(lambda _id, answer: self.live.forget(answer))
        self.past.cleared.connect(self.live.clear)
        self.settings.on_unsaved = lambda: self.desk.later(lambda _v: self.desk.notice.emit(
            "Dash could not save this setting. It holds until you close Dash.", "triangle-alert"))
        self.coach.kept.connect(self.past.refresh)
        self.coach.unsaved.connect(lambda text: self.desk.notice.emit(text, "triangle-alert"))
        self.coach.told.connect(lambda text: self.desk.notice.emit(text, "check"))
        self.docs.told.connect(lambda text: self.desk.notice.emit(text, "check"))
        self.past.removed.connect(lambda _id, _text: self.coach.look_back())
        self.past.cleared.connect(self.coach.look_back)
        self.past.failed.connect(lambda text: self.desk.notice.emit(text, "triangle-alert"))
        for bridge, told in ((self.live, self.live.state_changed), (self.coach, self.coach.changed),
                             (self.sound, self.sound.changed), (self.models, self.models.finished)):
            told.connect(self._update_tray)
        self.models.finished.connect(self._use_new_files)
        self.window.visibleChanged.connect(self._put_away)
        self.models.finished.connect(self.models.refresh)
        self.prefs.changed.connect(self._changed)
        self.app.aboutToQuit.connect(self._quitting)
        self.app.applicationStateChanged.connect(self._came_back)
        self.app.installEventFilter(self)
        self.overlay.visibleChanged.connect(lambda shown: shown and self._share())
        self._share()

    def _share(self) -> None:
        """Whether others see the answer window. A promise the system can't keep is taken back."""
        handle = 0 if desktop.LINUX else int(self.overlay.winId())
        if not desktop.prepare_overlay(handle, self.settings.get("overlay.in_capture")):
            self.settings.set("overlay.in_capture", True)
            self.desk.later(lambda _v: self.desk.notice.emit(
                "This computer can't hide the answer window. Others still see it.", "triangle-alert"))
        self.desk.guard_again()

    def _changed(self, key: str) -> None:
        if key == "overlay.in_capture":
            self._share()
        elif key == "audio.model":
            self.models.refresh()
            self._new_model = self.live.on
            self._use_new_files()
        elif key in ("audio.source", "audio.device"):
            self.live.dismiss()  # what went wrong was about the device before
            if self.live.on:
                self.live.restart()
        elif key in ("memory.turns", "memory.images"):
            self.session.memory.resize(self.settings.get("memory.turns"),
                                       self.settings.get("memory.images"))
        elif key.startswith("stt."):
            if key == "stt.provider":
                self.live.dismiss()
            self.keys.changed.emit()
            if self.live.on:
                self.live.restart()
        elif key.startswith("provider") or key.endswith(".url") or key in (
                "other.model", "ollama.model", "ollama.works"):
            self.keys.changed.emit()

    def _use_new_files(self) -> None:
        """Another speech model was chosen while listening. It takes over once it is here."""
        if self._new_model and self.models.ready:
            self._new_model = False
            if self.live.on:
                self.live.restart()

    def _put_away(self, visible: bool) -> None:
        """No microphone stays open behind a closed window, except for listening itself."""
        if not visible:
            self.sound.stop()
            self.coach.finish()

    def _explain(self) -> None:
        """Listening did not start: say so wherever the person is."""
        trouble = self.live.problem
        if trouble and not self.window.isActive():
            self.desk.notice.emit(trouble["title"], "triangle-alert")
        if trouble:
            call(self.window, "open", "session")

    def _came_back(self, state) -> None:
        if state != Qt.ApplicationState.ApplicationActive:
            return
        self.desk.came_back()
        # A click on the Dock icon brings the window back; a click on the overlay does not.
        if (desktop.MAC and not self.window.isVisible() and not self.bar.isVisible()
                and not self.overlay.geometry().contains(QCursor.pos())):
            self.show()

    def eventFilter(self, _item, event) -> bool:
        # Command+Q, the Dock menu and signing out all mean leave, not hide.
        if event.type() == QEvent.Type.Quit and shiboken6.isValid(self.window):
            self.window.setProperty("quitting", True)
        return False

    # -- shortcuts -------------------------------------------------------------

    def _pressed(self, name: str) -> None:
        if self.updates.must and not self.live.on:
            self.show()
            return
        actions = {
            "listen": self.live.toggle, "dictate": self.dictate.toggle, "text": self.desk.read_selection,
            "back": lambda: self.live.move(-1), "forward": lambda: self.live.move(1),
            "clear": self.live.clear,
            "groq": lambda: self._use("groq"), "gemini": lambda: self._use("gemini"),
            "screen": lambda: self._without_overlay(self.desk.take_screen),
            "region": lambda: self._without_overlay(self.desk.pick_area),
        }
        if name == "bar":
            QMetaObject.invokeMethod(self.bar, "shortcut")
            return
        if name in actions:
            actions[name]()
        call(self.overlay, "shortcut", name)

    def _use(self, provider: str) -> None:
        self.settings.set("provider", provider)
        self.desk.notice.emit(f"{provider.title()} answers first now.", "zap")

    def _without_overlay(self, then) -> None:
        """Dash should not appear in its own picture of the screen."""
        if not self.overlay.isVisible() and not self.bar.isVisible() and not self.settings.get("tag.on") and not self.settings.get("frame.on"):
            then()
            return
        self.overlay.setProperty("away", True)

        def restore() -> None:
            if shiboken6.isValid(self.overlay):
                self.overlay.setProperty("away", False)

        def go() -> None:
            if then(restore) is not True:  # True: the picture comes later and calls `restore` itself
                restore()

        QTimer.singleShot(90, go)

    # -- tray ------------------------------------------------------------------

    def _tray(self) -> None:
        def image(*looks: str) -> QIcon:
            icon = QIcon()  # each size has its own drawing, so small ones stay clear
            for side in (16, 20, 24, 32, 40, 48, 64, 128):
                icon.addPixmap(QPixmap.fromImage(icons.logo(side, *looks)))
            return icon

        # The puff is grey at rest. Orange means listening.
        self.app.setWindowIcon(image())
        self._images = {"off": image("#8F857E", "#F7F3F0"), "on": image()}
        if desktop.MAC:
            # The menu bar draws a plain shape in its own colour.
            self._images["off"] = QIcon(QPixmap.fromImage(icons.outline(64)))
            self._images["off"].setIsMask(True)
        self.tray = QSystemTrayIcon(self._images["off"], self)
        menu = self._menu = QMenu()
        self._listen = QAction("Start listening", menu, triggered=lambda: self._pressed("listen"))
        menu.addAction(self._listen)
        menu.addAction(QAction("Show or hide answers", menu,
                               triggered=lambda: call(self.overlay, "shortcut", "hide")))
        menu.addSeparator()
        menu.addAction(QAction("Open Dash", menu, triggered=self.show))
        menu.addAction(QAction("Settings", menu, triggered=lambda: self.show("settings")))
        notes = menu.addMenu("Feedback")
        for kind, words in (("problem", "Report a problem"), ("idea", "Suggest an idea"),
                            ("review", "Leave a review")):
            notes.addAction(QAction(words, notes,
                                    triggered=lambda _on=False, kind=kind: self.desk.feedback(kind, "tray")))
        menu.addSeparator()
        menu.addAction(QAction("Quit Dash", menu, triggered=self.quit))
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.show() if reason == QSystemTrayIcon.ActivationReason.Trigger
            and not desktop.MAC else None)
        self._update_tray()
        self.tray.show()  # a tray that comes some seconds after sign-in takes it as well
        if desktop.LINUX and self.desk.start_hidden:
            QTimer.singleShot(20_000, self._be_found)
        if desktop.MAC:
            self._bar = QMenuBar()
            settings = QAction("Settings", self._bar, triggered=lambda: self.show("settings"))
            settings.setMenuRole(QAction.MenuRole.PreferencesRole)
            settings.setShortcut(QKeySequence("Ctrl+,"))  # shown as Command and comma
            self._bar.addMenu("Dash").addAction(settings)

    def _be_found(self) -> None:
        """Some desktops have no tray. Without a window Dash would run there and nobody could see it."""
        if shiboken6.isValid(self.window) and not self.desk.has_tray and not self.window.isVisible():
            self.window.showMinimized()

    def _update_tray(self) -> None:
        on, recording = self.live.on, self.coach.phase == "recording" or self.sound.on
        self.tray.setIcon(self._images["on" if on or recording else "off"])
        self.tray.setToolTip("Dash is listening" if on else "Dash is using the microphone"
                             if recording else "Dash is not listening")
        self._listen.setText("Stop listening" if on else "Start listening")

    def show(self, page: str = "") -> None:
        if isinstance(page, str) and page:
            call(self.window, "open", page)
        self.window.show()
        self.window.raise_()
        self.window.requestActivate()

    def quit(self) -> None:
        self.window.setProperty("quitting", True)
        self.app.quit()

    def close(self) -> None:
        """Take the interface down first; it still points at everything else."""
        shiboken6.delete(self.window)
        shiboken6.delete(self.engine)
        for last in (self.library.rejoin, self.history.rejoin, self.meetings.rejoin, self.past.pay, self.coach.mend):
            with contextlib.suppress(sqlite3.Error, OSError):  # one more try for what was busy
                last()
        self.library.close()
        self.history.close()
        self.meetings.close()

    def _quitting(self) -> None:
        self.desk.stop()
        self.calls.stop()
        self.updates.stop()
        self.models.stop()
        self.sound.close()
        self.coach.drop()
        self.dictate.close()
        self.session.closing = True  # the notes are written the next time Dash is open
        self.session.stop()
        self.settings.flush()
        self.tray.hide()


class Refused(OSError):
    """Dash may not write in its own folder."""


def _only_one(word: bytes) -> "QLockFile | None":
    """The lock that lets this copy run, or None after passing `word` on to the running Dash."""
    lock = QLockFile(str(paths.data_dir() / "running.lock"))
    lock.setStaleLockTime(0)  # only the end of the other Dash frees it, not time
    if lock.tryLock(0):
        return lock
    if lock.error() != QLockFile.LockError.LockFailedError:
        raise Refused(str(paths.data_dir()))
    knock(word)
    return None


def make_app() -> QApplication:
    os.environ.setdefault("QSG_DISTANCEFIELD_ANTIALIASING", "gray")     # letters without coloured edges, as thin as they are drawn
    drawn_by = []
    if desktop.LINUX:
        from dash_app.system import linux_portal

        drawn_by = linux_portal.window_system()
    app = QApplication([*sys.argv, *drawn_by])
    app.setApplicationName("Dash")
    app.setApplicationVersion(dash_app.__version__)
    if desktop.LINUX:
        app.setDesktopFileName(linux_portal.APP_ID)
    app.setQuitOnLastWindowClosed(False)
    load_fonts()
    return app


def load_fonts() -> None:
    for font in paths.asset("fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))


def _sorry(error: Exception) -> int:
    """The last resort: say in plain words that Dash cannot start."""
    _log.error("Dash could not start", exc_info=error)
    QMessageBox.critical(None, "Dash", "Dash could not start.\n\nRestart your computer and try again. "
                         "If it keeps happening, send the newest file from this folder to the people "
                         f"who make Dash:\n{paths.logs_dir()}")
    return 1


def _ask_again(error: OSError) -> bool:
    """Something is in the way that the person can clear. True to try once more."""
    _log.warning("Dash waits: %s", error)
    if isinstance(error, Unreadable):
        text = ("Dash can't open its settings right now.\n\nAnother program is using the file, such as "
                "a backup. Your settings are safe. Close that program, then press Retry.")
    else:
        try:
            place = f":\n{paths.data_dir()}"
        except OSError:
            place = "."
        text = ("Dash can't write in its own folder.\n\nCheck that the disk is not full and that you "
                f"may change files there, then press Retry{place}")
    button = QMessageBox.StandardButton
    return QMessageBox.warning(None, "Dash", text, button.Retry | button.Close,
                               button.Retry) == button.Retry


def _open(app: QApplication, hidden: bool) -> Shell:
    while True:
        try:
            return Shell(app, hidden=hidden, greet=not hidden)
        except Unreadable as error:
            if not _ask_again(error):
                raise


def _from_qt(_kind: object, _where: object, text: str) -> None:
    _log.warning("Qt: %s", re.sub(r"(?:https?:)?//(?!/)\S+", "(address)", text))
    reports.drawn(text)


def _report_from_here() -> None:
    """A crash while Dash is still opening counts as well."""
    try:
        reports.install(Settings())
    except (OSError, Unreadable):
        pass     # the start itself says what is wrong
    reports.watch()


def main() -> int:
    leaving = "--quit" in sys.argv  # the installer asks a running Dash to close
    if leaving and not paths.place().exists():
        return 0  # Dash never ran here, and asking must not leave a folder behind
    log.setup().info("Dash %s starting", dash_app.__version__)
    # An address may hold private words, so none of them is written down.
    qInstallMessageHandler(_from_qt)
    keys.use_native_store()
    desktop.prepare_app()
    app = make_app()
    while True:
        try:
            lock = _only_one(b"quit" if leaving else b"show")
            break
        except OSError as error:
            if leaving or not _ask_again(error):
                return 1
    if leaving:
        lock = lock or QLockFile(str(paths.data_dir() / "running.lock"))
        return 0 if lock.isLocked() or lock.tryLock(9000) else 1
    if lock is None:
        return 0
    _report_from_here()
    door = Door()  # before the slow part, so a second click finds this copy
    hidden = "--hidden" in sys.argv
    wait = None if hidden else opening.card(app)
    try:
        shell = _open(app, hidden)
    except Unreadable:
        return 1
    except Exception as error:
        return _sorry(error)
    finally:
        if wait:
            wait.close()

    door.answer(lambda word: shell.quit() if word == b"quit" else shell.show())
    code = app.exec()
    door.close()
    shell.close()
    lock.unlock()
    reports.rest()
    shell.updates.finish()  # the installer needs a Dash that is gone
    return code
