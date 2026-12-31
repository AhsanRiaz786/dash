"""Which app a call is in, told by who uses the microphone.

The system says which apps have it open. Dash never listens to find out, and nobody is asked for a permission.
"""

from __future__ import annotations

from typing import Iterable, NamedTuple, Optional


class Place(NamedTuple):
    name: str
    text: str
    wait: float  # so many seconds in a row, because some of these also take short voice messages


_CALLS, _CHATS, _BROWSERS = 3.0, 14.0, 9.0
# How the name of the program (Windows) or of the app (macOS) begins, in small letters.
_KNOWN = [
    (("zoom.exe", "us.zoom.", "zoom"), "Zoom", _CALLS),
    (("ms-teams", "msteams", "teams.exe", "microsoftteams", "com.microsoft.teams"), "Teams", _CALLS),
    (("webex", "ciscocollabhost", "ciscowebex", "atmgr", "cisco-systems.spark", "com.webex.", "com.cisco.webex"), "Webex", _CALLS),
    (("g2mcomm", "gotomeeting", "goto.exe", "com.logmein.goto"), "GoTo", _CALLS),
    (("com.apple.facetime", "com.apple.avconferenced"), "FaceTime", _CALLS),
    (("skype", "microsoft.skype", "com.skype."), "Skype", _CALLS),
    (("slack", "com.tinyspeck.slack"), "Slack", _CHATS),
    (("discord", "com.hnc.discord"), "Discord", _CHATS),
    (("whatsapp", "5319275a.whatsapp", "net.whatsapp."), "WhatsApp", _CHATS),
    (("telegram", "ru.keepcoder.telegram", "org.telegram."), "Telegram", _CHATS),
    (("signal.exe", "org.whispersystems.signal"), "Signal", _CHATS),
    (("chrome.exe", "com.google.chrome"), "Chrome", _BROWSERS),
    (("msedge.exe", "com.microsoft.edgemac"), "Edge", _BROWSERS),
    (("firefox", "mozilla.firefox", "org.mozilla.firefox"), "Firefox", _BROWSERS),
    (("com.apple.webkit.gpu", "com.apple.safari"), "Safari", _BROWSERS),
    (("brave", "com.brave."), "Brave", _BROWSERS),
    (("opera", "com.operasoftware."), "Opera", _BROWSERS),
    (("vivaldi", "com.vivaldi."), "Vivaldi", _BROWSERS),
    (("arc.exe", "thebrowsercompany.arc", "company.thebrowser."), "Arc", _BROWSERS),
]


def place(users: Iterable[str]) -> Optional[Place]:
    """The likeliest call among the apps that use the microphone. Apps made for calls count before browsers."""
    found = []
    for user in users:
        short = user.replace("\\", "#").rsplit("#", 1)[-1].lower()
        for starts, name, wait in _KNOWN:
            if short.startswith(starts):
                found.append(Place(name, f"Call in {name}" if wait == _BROWSERS else f"{name} call", wait))
                break
    return min(found, key=lambda one: (one.wait, one.name), default=None)
