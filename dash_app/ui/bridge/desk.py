"""The computer around Dash: shortcuts, clipboard, screen pictures, links."""

from __future__ import annotations

import platform
import threading
from typing import Dict, List

import shiboken6
from PySide6.QtCore import (Property, QMimeData, QObject, QPoint, QRect, QRectF, Qt, QTimer, QUrl, Signal,
                            Slot)
from PySide6.QtGui import (QAccessible, QColor, QCursor, QDesktopServices, QGuiApplication,
                           QKeySequence, QPainter, QRegion)

import dash_app
from dash_app.core.companies import COMPANIES
from dash_app.core import feedback, log, paths, reports, spec, store
from dash_app.engine import sources
from dash_app.system import chords, desktop
from dash_app.system.hotkeys import Hotkeys
from dash_app.ui.bridge.base import Bridge
from dash_app.ui.icons import ShotProvider

_log = log.get("desk")

# Windows leaves what carries this mark out of its clipboard history.
_NOT_KEPT = 'application/x-qt-windows-mime;value="ExcludeClipboardContentFromMonitorProcessing"'
_READ_BY_THEN = 900  # milliseconds

# Change this only when there is something new to tell. Each person sees it once.
EDITION = "smooth"

LINKS = {
    **{name: one.page for name, one in COMPANIES.items()},
    **{f"{name}.money": one.money for name, one in COMPANIES.items()},
    "elevenlabs": "https://elevenlabs.io/app/settings/api-keys",
    "deepgram": "https://console.deepgram.com",
    "assemblyai": "https://www.assemblyai.com/app/account",
    "mistral": "https://console.mistral.ai/api-keys",
    "ollama": "https://ollama.com/download",
    "source": "https://github.com/m-faizananwar/dash",
    "licences": "https://github.com/m-faizananwar/dash/blob/main/packaging/notices.py",
}


class Desk(Bridge):
    changed = Signal()
    pressed = Signal(str)          # a shortcut
    selected = Signal(str)         # text copied from the app in front
    picture = Signal(object)       # a QImage to ask about
    picking = Signal(QRect)        # show the area picker on this screen
    notice = Signal(str, str)      # a short message and an icon name
    wanted = Signal(str)           # bring the main window forward on this page

    def __init__(self, settings, shots: ShotProvider, hidden: bool = False, greet: bool = False) -> None:
        super().__init__()
        self._settings, self._shots, self._hidden, self._greet = settings, shots, hidden, greet
        self._microphones: List[str] = []
        self._failed: List[str] = []
        self._clashes: Dict[str, str] = {}
        self._damaged = list(store.damaged)
        self._guarded: List[QObject] = []
        self._keys = Hotkeys(lambda name: self.later(self.pressed.emit, name),
                             lambda: self.later(self.pressed.emit, "recall"),
                             lambda: self.later(lambda _v: self.changed.emit()))
        settings.on_change(lambda key, _v: self.claim() if key.startswith("hotkey.") else None)
        self._sent_to_settings = False
        self._reduce = desktop.reduce_motion()
        self._allowed = desktop.permissions()
        self._at_sign_in = desktop.starts_at_sign_in()

    # -- facts ---------------------------------------------------------------

    @Property(str, constant=True)
    def version(self) -> str:
        return dash_app.__version__

    @Property(str, constant=True)
    def edition(self) -> str:
        return EDITION

    @Property(bool, constant=True)
    def can_report(self) -> bool:
        """There is a place that crash reports could go to."""
        return reports.possible()

    @Slot(result="QVariant")
    def sample_report(self) -> List[Dict[str, str]]:
        return reports.sample()

    @Property(bool, constant=True)
    def start_hidden(self) -> bool:
        """The system started Dash at sign-in, so it stays out of the way."""
        return self._hidden

    @Slot(str)
    def chime(self, name: str) -> None:
        """One of the short sounds. The window makes sure that Dash does not listen meanwhile."""
        if self._settings.get("app.sounds"):
            desktop.play(str(paths.asset("sounds") / f"{name}.wav"))

    @Property(bool, constant=True)
    def greets(self) -> bool:
        """A person opened Dash, so it may begin with its opening."""
        return self._greet

    @Property(bool, constant=True)
    def mac(self) -> bool:
        return desktop.MAC

    @Property(bool, constant=True)
    def windows(self) -> bool:
        return desktop.WINDOWS

    @Property(bool, constant=True)
    def linux(self) -> bool:
        return desktop.LINUX

    @Property(bool, constant=True)
    def wayland(self) -> bool:
        if not desktop.LINUX:
            return False
        from dash_app.system import linux_portal

        return linux_portal.is_wayland()

    @Slot(result=bool)
    def see_through(self) -> bool:
        """Asked each time, because a compositor can be started or stopped while Dash runs."""
        return QGuiApplication.platformName() == "offscreen" or desktop.see_through()

    @Property(bool, constant=True)
    def can_hide_overlay(self) -> bool:
        return not desktop.LINUX

    @Property(bool, notify=changed)
    def has_tray(self) -> bool:
        """Asked afresh, because a desktop may offer its tray only some seconds after sign-in."""
        if not desktop.LINUX:
            return True
        from PySide6.QtWidgets import QSystemTrayIcon

        if QGuiApplication.platformName() == "offscreen":
            return True
        return QSystemTrayIcon.isSystemTrayAvailable()

    @Property(bool, notify=changed)
    def shortcuts_managed(self) -> bool:
        return self._keys.managed

    @Property(bool, notify=changed)
    def shortcuts_unavailable(self) -> bool:
        return self._keys.unavailable

    @Slot()
    def configure_shortcuts(self) -> None:
        if not self._keys.configure():
            self.notice.emit("Open your desktop's Keyboard Shortcuts settings to change Dash shortcuts.", "keyboard")

    @Property("QVariant", notify=changed)
    def damaged(self) -> List[str]:
        """Files that could not be read when Dash opened. A copy of each was kept."""
        return self._damaged

    @Property(bool, notify=changed)
    def read_only(self) -> bool:
        """The history file cannot be written to, so this visit is kept in memory only."""
        return bool(store.closed)

    @Slot()
    def forgive(self) -> None:
        self._damaged = []
        self.changed.emit()

    @Slot(result=bool)
    def drop_damaged(self) -> bool:
        """Delete the copies of files that could not be read. False when one is still there."""
        try:
            store.drop_damaged(paths.data_dir())
            self._damaged = []
        except OSError as error:
            _log.warning("A damaged file could not be deleted: %s", error)
            return False
        self.changed.emit()
        return True

    @Property(str, constant=True)
    def about_system(self) -> str:
        return f"{platform.system()} {platform.release()}, {platform.machine()}"

    @Property(bool, constant=True)
    def reduce_motion(self) -> bool:
        return self._reduce

    @Property(bool, notify=changed)
    def screen_reader(self) -> bool:
        return QAccessible.isActive()

    @Property("QVariant", notify=changed)
    def microphones(self) -> List[str]:
        return self._microphones

    @Property("QVariant", notify=changed)
    def permissions(self) -> Dict[str, bool]:
        return self._allowed

    @Property(str, constant=True)
    def key_store(self) -> str:
        return desktop.KEY_STORE

    @Property(str, constant=True)
    def tray_place(self) -> str:
        return desktop.TRAY_PLACE

    @Property(bool, constant=True)
    def can_start_at_sign_in(self) -> bool:
        return self._at_sign_in is not None

    @Property(bool, notify=changed)
    def at_sign_in(self) -> bool:
        return bool(self._at_sign_in)

    @Slot(bool)
    def start_at_sign_in(self, wanted: bool) -> None:
        self._at_sign_in = desktop.start_at_sign_in(wanted)
        self.changed.emit()
        if self._at_sign_in != wanted:
            self.notice.emit("The system did not allow that change.", "triangle-alert")

    @Slot()
    def came_back(self) -> None:
        """Dash is in front again. Permissions may have changed in the meantime."""
        allowed, before = desktop.permissions(), self._allowed
        self._allowed, self._at_sign_in = allowed, desktop.starts_at_sign_in()
        if allowed.get("accessibility") and not before.get("accessibility"):
            self.claim()
        self.changed.emit()

    @Property("QVariant", notify=changed)
    def screens(self) -> List[str]:
        return [screen.name() for screen in QGuiApplication.screens()]

    @Slot()
    def look_again(self) -> None:
        """Read the devices and permissions afresh."""
        def show(names: list) -> None:
            self._microphones = names
            self.changed.emit()
        self._allowed = desktop.permissions()
        self.run(sources.microphones, show)

    @Slot(str)
    def ask_permission(self, name: str) -> None:
        desktop.ask_permission(name)

    @Slot(str)
    def open(self, name: str) -> None:
        if name == "logs":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.logs_dir())))
        elif name == "data":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.data_dir())))
        elif name == "licences" and paths.licences_file().exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.licences_file())))
        elif name in LINKS:
            QDesktopServices.openUrl(QUrl(LINKS[name]))

    @Slot(str, str)
    def feedback(self, kind: str, screen: str) -> None:
        QDesktopServices.openUrl(QUrl(feedback.address(kind, screen)))

    @Slot(str)
    def copy(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)

    @Slot(QObject, str, str)
    def tint(self, window: QObject, background: str, text: str) -> None:
        if desktop.LINUX:
            return
        desktop.tint_title_bar(int(window.winId()), background, text)

    @Slot(QObject, float, float, float, float)
    def shape(self, window: QObject, x: float, y: float, width: float, height: float) -> None:
        """Clicks outside this part of a see-through window reach what is below it."""
        window.setMask(QRegion(QRect(round(x), round(y), round(width), round(height))))

    @Slot(result=str)
    def screen_of_mouse(self) -> str:
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        return screen.name() if screen else ""

    @Slot(str, result=QRect)
    def room(self, screen: str) -> QRect:
        """The part of a screen that no taskbar or menu bar covers."""
        found = next((one for one in QGuiApplication.screens() if one.name() == screen), QGuiApplication.primaryScreen())
        return found.availableGeometry() if found else QRect(0, 0, 1280, 800)

    @Slot(QObject)
    def guard(self, window: QObject) -> None:
        """This window follows the choice whether others see it."""
        self._guarded = [one for one in self._guarded if shiboken6.isValid(one) and one is not window] + [window]
        desktop.prepare_overlay(int(window.winId()), self._settings.get("overlay.in_capture"))

    def guard_again(self) -> None:
        for window in list(self._guarded):
            if shiboken6.isValid(window) and window.isVisible():
                self.guard(window)

    # -- shortcuts -------------------------------------------------------------

    @Property("QVariant", notify=changed)
    def failed(self) -> List[str]:
        """Shortcuts that do not work because something else has them."""
        return self._failed

    @Property("QVariant", notify=changed)
    def clashes(self) -> Dict[str, str]:
        """Which other shortcut of Dash itself already has the same keys."""
        return self._clashes

    @Slot()
    def claim(self) -> None:
        get = self._settings.get
        self._failed = self._keys.set(
            {name: get(f"hotkey.{name}") for name in spec.HOTKEYS},
            get("hotkey.double_tap_seconds") if get("hotkey.double_tap") else 0.0)
        mine = {name: chords.parse(get(f"hotkey.{name}") or "") for name in spec.HOTKEYS}
        order = list(mine)  # when another app holds the keys as well, the first of the two counts
        self._clashes = {}
        for name in self._failed:
            same = [other for other in order if other != name and mine[other] == mine[name]]
            owner = next((other for other in same if other not in self._failed), None) or next(
                (other for other in same if order.index(other) < order.index(name)), None)
            if owner:
                self._clashes[name] = owner
        self.changed.emit()

    @Slot()
    def release(self) -> None:
        """Let go of every shortcut, so a new one can be typed."""
        self._keys.set({})

    @Slot(str, result=str)
    def pretty(self, chord: str) -> str:
        return chords.pretty(chord)

    @Slot(int, int, result=str)
    def chord(self, key: int, modifiers: int) -> str:
        """The shortcut being pressed, or "" while only modifiers are held."""
        held = Qt.KeyboardModifier(modifiers)
        # Qt names the Mac keys the other way round.
        names = {Qt.KeyboardModifier.ControlModifier: "Cmd" if desktop.MAC else "Ctrl",
                 Qt.KeyboardModifier.MetaModifier: "Ctrl" if desktop.MAC else "Cmd",
                 Qt.KeyboardModifier.AltModifier: "Alt", Qt.KeyboardModifier.ShiftModifier: "Shift"}
        text = QKeySequence(key).toString()
        text = {"Return": "Enter", "Backtab": "Tab", "PgUp": "PageUp", "PgDown": "PageDown", "?": "/"}.get(text, text)
        found = chords.parse("+".join([n for m, n in names.items() if held & m] + [text]))
        return str(found) if found else ""

    # -- asking about what is on screen ------------------------------------------

    def _copied(self) -> QMimeData:
        """What the person copied last, to be put back afterwards."""
        clipboard, kept = QGuiApplication.clipboard(), QMimeData()
        current = clipboard.mimeData()
        if current is None:
            return kept
        for kind in current.formats():
            data = current.data(kind)
            if not data.isEmpty():  # a picture has no bytes under its own name
                kept.setData(kind, data)
        if current.hasImage():
            kept.setImageData(clipboard.image())
        return kept

    def write_out(self, text: str) -> None:
        """Put this text where the person is typing, in whichever app that is."""
        clipboard = QGuiApplication.clipboard()
        if self.wayland:
            clipboard.setText(text)
            self.notice.emit("Copied. Paste it where you want with Ctrl+V.", "copy")
            return
        if not desktop.permissions().get("accessibility", True):
            clipboard.setText(text)
            self.notice.emit("Copied. Allow Accessibility and Dash writes it for you.", "copy")
            return
        before, passing = self._copied(), QMimeData()
        passing.setText(text)
        passing.setData(_NOT_KEPT, b"1")
        clipboard.setMimeData(passing)
        number = desktop.clipboard_number()

        def put_back() -> None:
            if desktop.clipboard_number() == number:  # otherwise something newer was copied
                clipboard.setMimeData(before)

        # The other app reads the clipboard a moment after the keys were pressed.
        self.run(desktop.press_paste, lambda _done: QTimer.singleShot(_READ_BY_THEN, put_back))

    @Slot()
    def read_selection(self) -> None:
        """Copy the selected text, then put the clipboard back."""
        if self.wayland:
            self.notice.emit("On Wayland, copy the text with Ctrl+C and paste it into Dash.", "mouse-pointer-2")
            return
        clipboard = QGuiApplication.clipboard()
        before = self._copied()
        number = desktop.clipboard_number()
        threading.Thread(target=desktop.press_copy, daemon=True).start()
        tries = {"left": 60}  # some programs take seconds to copy, and the clipboard must come back
        timer = QTimer(self, interval=50)

        def look() -> None:
            tries["left"] -= 1
            copied = desktop.clipboard_number() != number
            if not copied and tries["left"] == 36:
                self.notice.emit("Select some text first, then press the shortcut.", "mouse-pointer-2")
            if not copied and tries["left"]:
                return
            timer.stop()
            timer.deleteLater()
            if not copied:
                return
            mime = clipboard.mimeData()
            files = any(url.isLocalFile() for url in mime.urls()) if mime is not None else False
            text = "" if files else clipboard.text().strip()
            clipboard.setMimeData(before)
            if text:
                self.selected.emit(text[:12_000])
            else:
                self.notice.emit("That is a file. Add it under Documents instead." if files else
                                 "Select some text first, then press the shortcut.", "mouse-pointer-2")

        timer.timeout.connect(look)
        timer.start()

    def _may_look(self) -> bool:
        """Without the permission a Mac would ask at every picture. So the page to allow it opens once, and after that Dash only says so."""
        if desktop.permissions().get("screen", True):
            return True
        if not self._sent_to_settings:
            self._sent_to_settings = True
            desktop.ask_permission("screen")
        self.notice.emit("Dash can't see the screen yet. Allow it once in System Settings, then open Dash again.", "scan")
        return False

    def _grab(self) -> tuple:
        from PySide6.QtGui import QImage

        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is None:
            return None, QImage()
        return screen, screen.grabWindow(0).toImage()

    @staticmethod
    def _part_of(image, whole: QRect, part: QRect):
        """The portal hands over all screens in one picture. This is the piece that one of them shows."""
        if image.isNull() or whole.isEmpty() or part == whole:
            return image
        across, down = image.width() / whole.width(), image.height() / whole.height()
        return image.copy(QRect(round((part.x() - whole.x()) * across), round((part.y() - whole.y()) * down),
                                round(part.width() * across), round(part.height() * down)))

    def _portal_grab(self, done, on_done=None) -> bool:
        """Run an XDG Desktop Portal screenshot asynchronously so the UI never freezes."""
        from PySide6.QtGui import QImage
        from dash_app.system import linux_portal

        def finish(image: QImage) -> None:
            if on_done is not None:
                on_done()
            done(image)

        def worker() -> QImage:
            return linux_portal.screenshot() or QImage()

        self.run(worker, finish, lambda _err: finish(QImage()))
        return True

    def glance(self, cover: QRect) -> "QImage | None":
        """A picture of the screen in use, asked for from another thread. `cover` hides the answer window in it."""
        if self.wayland:
            return None
        got: list = []
        done = threading.Event()

        def take(_value: object) -> None:
            try:
                if not desktop.permissions().get("screen", True):
                    return
                screen, image = self._grab()
                if screen is not None and not image.isNull():
                    spot = cover.intersected(screen.geometry()).translated(-screen.geometry().topLeft())
                    scale = image.width() / max(1, screen.geometry().width())
                    image.setDevicePixelRatio(1)
                    if not spot.isEmpty():
                        painter = QPainter(image)
                        painter.fillRect(QRectF(spot.x() * scale, spot.y() * scale, spot.width() * scale,
                                                spot.height() * scale), QColor("#808080"))
                        painter.end()
                    got.append(image)
            finally:
                done.set()

        self.later(take)
        done.wait(2)
        return got[0] if got else None

    @Slot()
    def take_screen(self, on_done=None):
        if not self._may_look():
            return False

        def deliver(image) -> None:
            if image.isNull():
                self.notice.emit("Dash can't see the screen. Check its permission in Settings.", "scan")
            else:
                self.picture.emit(image)

        if self.wayland:
            return self._portal_grab(deliver, on_done)
        _screen, image = self._grab()
        deliver(image)
        return False

    @Slot()
    def pick_area(self, on_done=None):
        if not self._may_look():
            return False

        def open_picker(screen, image) -> None:
            if screen is None or image.isNull():
                self.notice.emit("Dash can't see the screen. Check its permission in Settings.", "scan")
                return
            self._shots.image = image
            self.picking.emit(screen.geometry())

        if self.wayland:
            screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
            if screen is None:
                open_picker(None, None)
                return False
            whole, part = screen.virtualGeometry(), screen.geometry()
            return self._portal_grab(lambda image: open_picker(screen, self._part_of(image, whole, part)), on_done)
        screen, image = self._grab()
        open_picker(screen, image)
        return False

    @Slot(float, float, float, float)
    def area(self, x: float, y: float, width: float, height: float) -> None:
        """Parts of the screen from 0 to 1, so display scaling does not matter."""
        image = self._shots.image
        box = QRect(QPoint(round(x * image.width()), round(y * image.height())),
                    QPoint(round((x + width) * image.width()) - 1,
                           round((y + height) * image.height()) - 1))
        if box.width() >= 8 and box.height() >= 8:
            self.picture.emit(image.copy(box))

    def stop(self) -> None:
        self._keys.stop()

