"""Which app a call is in, told by who uses the microphone.

The system says which apps have it open. Dash never listens to find out, and nobody is asked for a permission.
A browser has many sites in it, so there the title of its window says which one, where the system tells it.
"""

from __future__ import annotations

import re
from typing import Iterable, List, NamedTuple, Optional, Tuple

from dash_app.system import desktop


class Place(NamedTuple):
    name: str
    text: str
    wait: float  # so many seconds in a row, because some of these also take short voice messages


_CALLS, _CHATS, _BROWSERS = 3.0, 14.0, 9.0
# How the name of the program (Windows/Linux) or of the app (macOS) begins, in small letters.
_KNOWN = [
    (("zoom.exe", "zoomvideo", "us.zoom.", "zoom.real"), "Zoom", _CALLS),
    (("ms-teams", "msteams", "teams.exe", "com.microsoft.teams", "teams-for-linux"), "Teams", _CALLS),
    (("webex", "ciscocollabhost", "ciscowebex", "atmgr", "cisco-systems.spark", "com.webex.", "com.cisco.webex"), "Webex", _CALLS),
    (("g2mcomm", "gotomeeting", "goto.exe", "com.logmein.goto"), "GoTo", _CALLS),
    (("com.apple.facetime", "com.apple.avconferenced"), "FaceTime", _CALLS),
    (("skype.exe", "microsoft.skype", "com.skype.", "skypeforlinux"), "Skype", _CALLS),
    (("ringcentral", "com.ringcentral."), "RingCentral", _CALLS),
    (("dialpad", "com.electron.dialpad"), "Dialpad", _CALLS),
    (("8x8 work", "com.electron.8x8"), "8x8", _CALLS),
    (("jitsi", "org.jitsi."), "Jitsi", _CALLS),
    (("chime.exe", "com.amazon.amazon-chime"), "Chime", _CALLS),
    (("tuple.exe", "app.tuple."), "Tuple", _CALLS),
    (("gather.exe", "com.gather."), "Gather", _CALLS),
    (("slack", "91750d7e.slack", "com.tinyspeck.slack"), "Slack", _CHATS),
    (("discord", "com.hnc.discord"), "Discord", _CHATS),
    (("whatsapp", "5319275a.whatsapp", "net.whatsapp"), "WhatsApp", _CHATS),
    (("telegram", "ru.keepcoder.telegram", "org.telegram.", "com.tdesktop."), "Telegram", _CHATS),
    (("signal.exe", "org.whispersystems.signal", "signal-desktop"), "Signal", _CHATS),
    (("viber", "com.viber."), "Viber", _CHATS),
    (("line.exe", "jp.naver.line"), "LINE", _CHATS),
    (("messenger.exe", "facebook.317180b0bb486", "com.facebook.archon"), "Messenger", _CHATS),
    (("lark.exe", "feishu.exe", "com.electron.lark", "com.larksuite.", "com.bytedance.lark"), "Lark", _CHATS),
    (("element.exe", "im.riot.", "element-desktop"), "Element", _CHATS),
    (("wire.exe", "com.wearezeta."), "Wire", _CHATS),
    (("mattermost", ), "Mattermost", _CHATS),
    (("cliq.exe", "com.zoho.cliq"), "Cliq", _CHATS),
    (("chrome.exe", "com.google.chrome", "org.chromium.", "google-chrome", "chrome", "chromium"), "Chrome", _BROWSERS),
    (("msedge.exe", "com.microsoft.edgemac", "microsoft-edge"), "Edge", _BROWSERS),
    (("firefox", "mozilla.firefox", "org.mozilla."), "Firefox", _BROWSERS),
    (("com.apple.webkit.gpu", "com.apple.safari"), "Safari", _BROWSERS),
    (("brave.exe", "com.brave.", "brave"), "Brave", _BROWSERS),
    (("opera", "com.operasoftware."), "Opera", _BROWSERS),
    (("vivaldi", "com.vivaldi."), "Vivaldi", _BROWSERS),
    (("arc.exe", "thebrowsercompany.arc", "company.thebrowser.browser"), "Arc", _BROWSERS),
    (("dia.exe", "company.thebrowser.dia"), "Dia", _BROWSERS),
    (("comet.exe", ), "Comet", _BROWSERS),
    (("com.openai.atlas", ), "Atlas", _BROWSERS),
    (("zen.exe", "app.zen-browser.", "zen-bin"), "Zen", _BROWSERS),
    (("duckduckgo", "com.duckduckgo."), "DuckDuckGo", _BROWSERS),
    (("librewolf", "io.gitlab.librewolf"), "LibreWolf", _BROWSERS),
    (("com.kagi.kagimacos", ), "Orion", _BROWSERS),
]
# How the title of the window begins or ends while such a site is open, without the name of the browser.
_SITES = [(re.compile(words, re.I), name) for words, name in (
    (r"^meet\s*[-\u2013\u2014:]|google meet$|^google meet", "Google Meet"),
    (r"(^|\| )microsoft teams( |$)", "Teams"),
    (r"^zoom( |$)|[-|] zoom$|zoom (meeting|webinar)", "Zoom"),
    (r"^(cisco )?webex|webex( meetings| app)?$", "Webex"),
    (r"^discord( |$)|[-|] discord$", "Discord"),
    (r"^whatsapp( |$)", "WhatsApp"),
    (r"[-|] slack$|^slack( |$)|^huddle", "Slack"),
    (r"^messenger( |$)|[-|] messenger$", "Messenger"),
    (r"^telegram( |$)", "Telegram"),
    (r"whereby$|^whereby", "Whereby"),
    (r"jitsi meet$", "Jitsi"),
    (r"^goto( |$)|gotomeeting", "GoTo"),
    (r"^ringcentral", "RingCentral"),
    (r"^(zoho )?meeting \| zoho|zoho meeting$", "Zoho Meeting"))]
# What a browser adds: its own name, the profile, and how many more tabs there are.
_ADDED = re.compile(r"( and \d+ more pages?)?( - [^-|]{1,40})? - microsoft\W*edge$"
                    r"|\s[-\u2013\u2014]\s(google chrome|chromium|mozilla firefox|firefox|brave|opera|vivaldi|arc|dia|comet|zen browser|duckduckgo|librewolf)"
                    r"( private browsing)?$", re.I)


def _known(user: str) -> Optional[Tuple[Tuple[str, ...], str, float]]:
    short = user.replace("\\", "#").rsplit("#", 1)[-1].lower()
    if short == "zoom":
        return _KNOWN[0]
    return next((one for one in _KNOWN if short.startswith(one[0])), None)


def site(titles: Iterable[str]) -> str:
    """The name of the calling site that one of these windows shows, or nothing."""
    for title in titles:
        bare = re.sub(r"^(\(\d+\+?\)|[^\w(]+)\s*", "", _ADDED.sub("", title.strip()))     # without a count of messages or a red dot
        for words, name in _SITES:
            if words.search(bare):
                return name
    return ""


def place(users: Iterable[str], titles: Iterable[str] = ()) -> Optional[Place]:
    """The likeliest call among the apps that use the microphone. Apps made for calls count before browsers."""
    found = [Place(name, f"Call in {name}" if wait == _BROWSERS else f"{name} call", wait)
             for _starts, name, wait in filter(None, map(_known, users))]
    best = min(found, key=lambda one: (one.wait, one.name), default=None)
    if best and best.wait == _BROWSERS and (known := site(titles)):
        return best._replace(text=f"{known} call")
    return best


def look() -> Optional[Tuple[List[str], List[str]]]:
    """Who uses the microphone, and what the windows of that browser are called. The titles are only compared here, never kept."""
    users = desktop.microphone_users()
    if users is None:
        return None
    best = place(users)
    if not best or best.wait != _BROWSERS:
        return users, []
    starts = next(one[0] for one in _KNOWN if one[1] == best.name)
    return users, desktop.window_titles(starts)
