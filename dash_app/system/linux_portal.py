"""XDG Desktop Portal helpers for Linux (Wayland detection, settings, screenshots)."""

from __future__ import annotations

import os
import secrets
import sys
import time
from pathlib import Path
from typing import List, Optional

from dash_app.core import log

_log = log.get("portal")

APP_ID = "io.github.m-faizananwar.dash"
PORTAL_BUS = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
REGISTRY_IFACE = "org.freedesktop.host.portal.Registry"
SETTINGS_IFACE = "org.freedesktop.portal.Settings"
SCREENSHOT_IFACE = "org.freedesktop.portal.Screenshot"
REQUEST_IFACE = "org.freedesktop.portal.Request"


def is_wayland() -> bool:
    """Whether the person's desktop is Wayland, also when Dash's own windows go through X11. Never in offscreen tests."""
    if "PySide6.QtGui" in sys.modules:
        from PySide6.QtGui import QGuiApplication

        app = QGuiApplication.instance()
        if app is not None and app.platformName() != "xcb":
            return app.platformName().startswith("wayland")
    return (
        os.environ.get("XDG_SESSION_TYPE", "").strip().lower() == "wayland"
        or bool(os.environ.get("WAYLAND_DISPLAY", "").strip())
    )


def window_system() -> List[str]:
    """What Qt is told at the start. Wayland lets no app place its windows or keep them above others,
    and the answer window needs both, so Dash goes through the X11 that Wayland desktops bring along."""
    if os.environ.get("QT_QPA_PLATFORM") or not os.environ.get("DISPLAY") or not is_wayland():
        return []
    return ["-platform", "xcb;wayland"]


def register_host_app(conn) -> None:
    """Tell xdg-desktop-portal >= 1.20 which .desktop ID owns this D-Bus connection."""
    try:
        from jeepney import DBusAddress, new_method_call

        msg = new_method_call(
            DBusAddress(PORTAL_PATH, bus_name=PORTAL_BUS, interface=REGISTRY_IFACE),
            "Register",
            "sa{sv}",
            (APP_ID, {}),
        )
        conn.send_and_get_reply(msg, timeout=1.0)
    except Exception as error:
        _log.debug("Host portal registry skipped: %s", error)


def _unwrap_variant(value):
    while isinstance(value, tuple) and len(value) == 2 and value[0] == "v":
        value = value[1]
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], str):
        return value[1]
    return value


def _read_portal_setting(conn, namespace: str, key: str, timeout: float):
    from jeepney import DBusAddress, new_method_call
    from jeepney.wrappers import DBusErrorResponse

    address = DBusAddress(PORTAL_PATH, bus_name=PORTAL_BUS, interface=SETTINGS_IFACE)
    try:
        reply = conn.send_and_get_reply(
            new_method_call(address, "ReadOne", "ss", (namespace, key)),
            timeout=timeout,
        )
        return _unwrap_variant(reply.body[0]) if reply.body else None
    except DBusErrorResponse as error:
        if "UnknownMethod" not in str(error):
            return None
    except Exception:
        return None
    try:
        reply = conn.send_and_get_reply(
            new_method_call(address, "Read", "ss", (namespace, key)),
            timeout=timeout,
        )
        return _unwrap_variant(reply.body[0]) if reply.body else None
    except Exception:
        return None


def _kde_reduced_motion() -> bool:
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    config_dir = Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".config"
    kdeglobals = config_dir / "kdeglobals"
    try:
        lines = kdeglobals.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return False
    in_kde = False
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            in_kde = line == "[KDE]"
            continue
        if in_kde and "=" in line:
            key, _, val = line.partition("=")
            if key.strip() == "AnimationDurationFactor":
                try:
                    return float(val.strip()) == 0.0
                except ValueError:
                    return False
    return False


def read_reduced_motion(timeout: float = 0.4) -> bool:
    """Ask the XDG Settings portal, GNOME settings or KDE config whether animations are off."""
    try:
        from jeepney.io.blocking import open_dbus_connection

        conn = open_dbus_connection("SESSION")
        try:
            reduced = _read_portal_setting(conn, "org.freedesktop.appearance", "reduced-motion", timeout)
            if reduced is not None:
                return int(reduced) == 1
            animations = _read_portal_setting(conn, "org.gnome.desktop.interface", "enable-animations", timeout)
            if animations is not None:
                return not bool(animations)
        finally:
            conn.close()
    except Exception as error:
        _log.debug("Settings portal unavailable: %s", error)
    return _kde_reduced_motion()


def request_path(conn, token: str) -> str:
    """Predict the portal Request object path for this D-Bus connection and token."""
    sender = conn.unique_name.lstrip(":").replace(".", "_")
    return f"/org/freedesktop/portal/desktop/request/{sender}/{token}"


def wait_response(conn, path: str, timeout: float, stopped=lambda: False):
    """Wait for org.freedesktop.portal.Request::Response on `path`, until `stopped` says to give up."""
    from jeepney import MessageType

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and not stopped():
        try:
            msg = conn.receive(timeout=min(0.5, max(0.05, deadline - time.monotonic())))
        except TimeoutError:
            continue
        if (
            msg.header.message_type == MessageType.signal
            and msg.header.fields.get(1) == path
            and msg.header.fields.get(2) == REQUEST_IFACE
            and msg.header.fields.get(3) == "Response"
        ):
            return msg.body[0], msg.body[1]
    raise TimeoutError("Portal request timed out")


def subscribe_signal(conn, path: Optional[str], interface: str, member: str) -> None:
    """Subscribe to a D-Bus signal before making the request that triggers it."""
    from jeepney import MatchRule, message_bus

    rule = MatchRule(type="signal", sender=PORTAL_BUS, interface=interface, member=member, path=path)
    conn.send_and_get_reply(message_bus.AddMatch(rule), timeout=1.0)


def _delete_picture(path: Path, since: float) -> None:
    """Some desktops leave every picture in the Pictures folder. Only one made for this request goes."""
    try:
        if path.is_file() and path.stat().st_mtime >= since - 1:
            path.unlink()
    except OSError:
        pass


def screenshot(timeout: float = 30.0) -> Optional[object]:
    """Capture the screen through org.freedesktop.portal.Screenshot (returns QImage or None)."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QImage
    from jeepney import DBusAddress, new_method_call
    from jeepney.io.blocking import open_dbus_connection

    since = time.time()
    conn = open_dbus_connection("SESSION")
    try:
        register_host_app(conn)
        token = f"dash_shot_{secrets.token_hex(8)}"
        path = request_path(conn, token)
        subscribe_signal(conn, path, REQUEST_IFACE, "Response")
        address = DBusAddress(PORTAL_PATH, bus_name=PORTAL_BUS, interface=SCREENSHOT_IFACE)
        conn.send_and_get_reply(
            new_method_call(
                address,
                "Screenshot",
                "sa{sv}",
                ("", {"handle_token": ("s", token), "interactive": ("b", False)}),
            ),
            timeout=2.0,
        )
        code, results = wait_response(conn, path, timeout)
        if code != 0 or "uri" not in results:
            return None
        uri = _unwrap_variant(results["uri"])
        local = QUrl(str(uri)).toLocalFile()
        if not local:
            return None
        local_path = Path(local)
        image = QImage(str(local_path))
        result = image.copy() if not image.isNull() else None
        _delete_picture(local_path, since)
        return result
    except Exception as error:
        _log.warning("Portal screenshot failed: %s", error)
        return None
    finally:
        conn.close()
