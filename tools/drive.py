"""Runs Dash against the mock provider and works it with real mouse and key events.

    python tools/drive.py scenes/welcome.py --out shots --scale 1.5

A scene is a Python file with `def play(d)`. `d` clicks, types and takes pictures.
Data goes to a throwaway folder unless DASH_HOME is set.
"""

from __future__ import annotations

import argparse
import os
import runpy
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]


class Driver:
    def __init__(self, app, shell, out: Path, url: str) -> None:
        self.app, self.shell, self.out, self.url = app, shell, out, url
        self.window, self.overlay = shell.window, shell.overlay
        self.set, self.get = shell.settings.set, shell.settings.get
        self.trouble: list = []

    def wait(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.004)

    def until(self, test, seconds: float = 10) -> bool:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if test():
                return True
            self.wait(0.03)
        self.trouble.append("timed out waiting")
        print("TIMED OUT", flush=True)
        return False

    def items(self, window=None):
        stack = [(window or self.window).contentItem()]
        while stack:
            item = stack.pop()
            if not item.isVisible() or item.opacity() < 0.05:
                continue
            yield item
            stack.extend(reversed(item.childItems()))

    def find(self, words: str, window=None, kind: str = "", nth: int = 0):
        """The nth visible item whose text or hint is `words`."""
        found = []
        for item in self.items(window):
            name = item.metaObject().className().split("_QML")[0]
            if kind and name != kind:
                continue
            for prop in ("text", "hint", "title", "label", "placeholder"):
                if item.property(prop) == words:
                    found.append(item)
                    break
        return found[nth] if len(found) > nth else None

    def centre(self, item):
        from PySide6.QtCore import QPointF
        return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()

    def bring(self, item) -> None:
        """Scroll the page until the item can be seen, as a person would."""
        from PySide6.QtCore import QPointF

        page = item.parentItem()
        while page and (page.property("contentY") is None or page.property("lead") is None):
            page = page.parentItem()
        if not page:
            return
        y, room = item.mapToItem(page, QPointF(0, 0)).y(), page.height()
        if y < 0 or y + item.height() > room:
            most = max(0, page.property("contentHeight") - room)
            page.setProperty("contentY", max(0, min(most, page.property("contentY") + y - room / 3)))
            self.wait(0.1)

    def click(self, words, window=None, kind: str = "", nth: int = 0, pause: float = 0.35) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        window = window or self.window
        item = self.find(words, window, kind, nth) if isinstance(words, str) else words
        if item is None:
            self.trouble.append(f"not found: {words}")
            print("NOT FOUND", words, flush=True)
            return
        self.bring(item)
        point = self.centre(item)
        QTest.mouseMove(window, point)
        self.wait(0.08)
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
        self.wait(pause)

    def type(self, text: str, window=None) -> None:
        from PySide6.QtTest import QTest
        for letter in text:
            QTest.keyClick(window or self.window, letter)
            self.wait(0.004)

    def key(self, key, modifiers=None, window=None) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        QTest.keyClick(window or self.window, key, modifiers or Qt.KeyboardModifier.NoModifier)
        self.wait(0.15)

    def shot(self, name: str, window=None) -> None:
        window = window or self.window
        self.app.processEvents()
        image = window.grabWindow()
        self.out.mkdir(parents=True, exist_ok=True)
        image.save(str(self.out / f"{name}.png"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("scene")
    parser.add_argument("--out", default="shots")
    parser.add_argument("--scale", default="1")
    parser.add_argument("--models", default="", help="folder that already holds the speech files")
    parser.add_argument("--opening", action="store_true", help="begin with the opening")
    parser.add_argument("--size", default="")
    options = parser.parse_args()
    os.environ["QT_SCALE_FACTOR"] = options.scale
    os.environ["QT_FORCE_STDERR_LOGGING"] = "1"
    # Animations must advance even while the display is asleep.
    os.environ.setdefault("QSG_RENDER_LOOP", "basic")
    os.environ.setdefault("QSG_DISTANCEFIELD_ANTIALIASING", "gray")      # as in Dash itself
    os.environ.setdefault("QT_D3D_NO_VBLANK_THREAD", "1")
    if os.environ.get("DASH_HOME"):
        return run(options, Path(os.environ["DASH_HOME"]))
    from throwaway import throwaway
    with throwaway("drive") as home:
        return run(options, home)


def run(options: argparse.Namespace, home: Path) -> int:
    os.environ["DASH_HOME"] = str(home)
    if options.models:
        (home / "models").mkdir(parents=True, exist_ok=True)
        for folder in Path(options.models).iterdir():
            target = home / "models" / folder.name
            if folder.is_dir() and not target.exists():
                target.mkdir()
                for file in folder.iterdir():
                    os.link(file, target / file.name)

    import keyring
    import mock_provider
    from conftest import MemoryKeyring
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    keyring.set_keyring(MemoryKeyring())
    mock_provider.play_companies()
    server = mock_provider.serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"

    from dash_app.core import paths
    from dash_app.core.settings import Settings
    settings = Settings()
    settings.update({"groq.url": f"{url}/openai/v1", "gemini.url": f"{url}/v1beta",
                     "ollama.url": url})
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    for font in paths.asset("fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))

    from dash_app.system import desktop
    from dash_app.ui.shell import Shell
    desktop.play = lambda file: print("sound:", Path(file).stem)
    scene = runpy.run_path(options.scene)
    if "prepare" in scene:
        scene["prepare"](settings, home)
    shell = Shell(app, greet=options.opening)
    warnings: list = []
    shell.engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
    driver = Driver(app, shell, Path(options.out), url)
    if options.size:
        width, height = map(int, options.size.split("x"))
        shell.window.resize(width, height)
    try:
        driver.wait(0.6)
        scene["play"](driver)
    finally:
        shell._quitting()
        shell.close()
        server.shutdown()
    for line in dict.fromkeys(warnings):
        print("QML:", line)
    print("done", "with trouble" if driver.trouble else "cleanly")
    return 1 if driver.trouble else 0


if __name__ == "__main__":
    sys.exit(main())
