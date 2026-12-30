"""Builds the icon set of the app and the website from a copy of Phosphor Icons.

    python tools/icon_set.py <the assets folder of the @phosphor-icons/core package>

Each icon keeps three drawings: bold lines, a soft area for a chosen state, and a solid one.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

APP = {
    "play": "play", "pause": "pause", "square": "stop", "mic": "microphone",
    "mic-off": "microphone-slash", "volume-2": "speaker-high", "monitor": "monitor",
    "key-round": "key", "eye": "eye", "eye-off": "eye-slash", "check": "check", "x": "x",
    "chevron-right": "caret-right", "chevron-left": "caret-left", "chevron-down": "caret-down",
    "chevron-up": "caret-up", "copy": "copy", "refresh-cw": "arrows-clockwise", "trash-2": "trash",
    "search": "magnifying-glass", "file-text": "file-text", "upload": "upload-simple",
    "settings": "gear-six", "history": "clock-counter-clockwise", "messages-square": "chats",
    "audio-lines": "waveform", "keyboard": "keyboard", "panel-top": "app-window",
    "shield": "shield-check", "info": "info", "star": "star", "download": "download-simple",
    "external-link": "arrow-square-out", "lock": "lock-simple", "pin": "push-pin",
    "pin-off": "push-pin-slash", "triangle-alert": "warning", "wifi-off": "wifi-slash",
    "clock": "clock", "user-round": "user", "code": "code", "briefcase": "briefcase",
    "users": "users", "headphones": "headphones", "sliders-horizontal": "sliders-horizontal",
    "sun": "sun", "moon": "moon", "list": "list-bullets", "align-left": "text-align-left",
    "pencil": "pencil-simple", "plus": "plus", "minus": "minus",
    "corner-down-left": "arrow-elbow-down-left", "scan": "scan", "crop": "crop",
    "mouse-pointer-2": "cursor", "folder": "folder", "rotate-ccw": "arrow-counter-clockwise",
    "circle-help": "question", "hand": "hand", "power": "power", "zap": "lightning",
    "gauge": "gauge", "laptop": "laptop", "cpu": "cpu", "message-circle": "chat-circle",
    "move": "arrows-out-cardinal", "ear": "ear", "type": "text-t", "scale": "scales",
    "plug": "plugs", "timer": "timer", "hard-drive": "hard-drive", "megaphone": "megaphone",
    "lightbulb": "lightbulb", "bug": "bug", "heart": "heart",
    "list-checks": "list-checks",
}
SITE = {
    "AlignLeft": "text-align-left", "AppWindow": "app-window", "ArrowUp": "arrow-up",
    "AudioLines": "waveform", "Ban": "prohibit", "Bell": "bell", "BellRing": "bell-ringing",
    "BookOpen": "book-open", "Briefcase": "briefcase", "Bug": "bug",
    "CalendarDays": "calendar-dots", "CalendarPlus": "calendar-plus", "Captions": "subtitles",
    "CaptionsOff": "subtitles-slash", "Check": "check", "ChevronDown": "caret-down",
    "ChevronLeft": "caret-left", "ChevronRight": "caret-right", "ChevronUp": "caret-up",
    "ChevronsDown": "caret-double-down", "ChevronsLeftRight": "arrows-horizontal",
    "Circle": "circle", "CircleAlert": "warning-circle", "CircleCheck": "check-circle",
    "CircleHelp": "question", "Clock": "clock", "Cloud": "cloud", "Code": "code", "Copy": "copy",
    "CornerUpLeft": "arrow-bend-up-left", "Cpu": "cpu", "Crop": "crop",
    "Download": "download-simple", "ExternalLink": "arrow-square-out", "Eye": "eye",
    "FileCheck2": "seal-check", "FileText": "file-text", "FileX2": "file-x", "Hammer": "hammer",
    "HardDrive": "hard-drive",
    "Hand": "hand", "Handshake": "handshake", "Headphones": "headphones", "Heart": "heart",
    "History": "clock-counter-clockwise", "Hourglass": "hourglass", "Inbox": "tray",
    "Info": "info", "KeyRound": "key", "Keyboard": "keyboard", "Laptop": "laptop",
    "Lightbulb": "lightbulb", "List": "list-bullets", "ListChecks": "list-checks",
    "Maximize": "corners-out", "Megaphone": "megaphone", "Menu": "list",
    "MessageCircle": "chat-circle", "MessageCircleQuestionMark": "chat-circle-text",
    "MessagesSquare": "chats", "Mic": "microphone", "Minus": "minus",
    "MonitorUp": "monitor-arrow-up", "Moon": "moon", "MousePointer2": "cursor",
    "MousePointerClick": "cursor-click",
    "PackageOpen": "package", "PanelTop": "app-window", "Pause": "pause",
    "Pencil": "pencil-simple", "PhoneOff": "phone-slash", "Pin": "push-pin", "Play": "play",
    "Plus": "plus", "RotateCcw": "arrow-counter-clockwise", "Scale": "scales", "Scan": "scan",
    "Shield": "shield-check", "Wifi": "wifi-high",
    "School": "chalkboard-teacher", "Search": "magnifying-glass", "SearchX": "binoculars",
    "Send": "paper-plane-right", "Settings": "gear-six", "ShieldAlert": "shield-warning",
    "Shuffle": "shuffle", "SlidersHorizontal": "sliders-horizontal", "Sparkle": "sparkle",
    "Square": "stop", "SquareDashedMousePointer": "selection", "Star": "star", "Sun": "sun",
    "Target": "target", "Trash2": "trash", "Type": "text-t", "Upload": "upload-simple",
    "UserRound": "user", "Users": "users", "Video": "video-camera", "Volume2": "speaker-high",
    "VolumeX": "speaker-slash", "X": "x",
    "Teams": "microsoft-teams-logo", "Slack": "slack-logo", "Discord": "discord-logo",
    "WhatsApp": "whatsapp-logo",
}
SOLID = {"play", "pause", "square", "star", "pin", "heart",
         "Play", "Pause", "Square", "Star", "Pin", "Heart",
         "Teams", "Slack", "Discord", "WhatsApp"}

# The small move an icon makes when the pointer is on its button. Everything else grows a little.
MOVES = {
    "turn": "RotateCcw Settings Plus X Star Sun History Shuffle", "right": "ChevronRight Send Play",
    "left": "ChevronLeft CornerUpLeft", "down": "ChevronDown ChevronsDown Download",
    "up": "ChevronUp Upload ArrowUp MonitorUp FileText", "out": "ExternalLink Maximize Copy",
    "tilt": "Pencil Trash2 KeyRound Moon Search Hand Pin Bug Bell BellRing Hammer Megaphone "
            "MessagesSquare MessageCircle Mic Heart",
}
MOVE = {name: move for move, names in MOVES.items() for name in names.split()}

SITE_HEAD = """\
// Made by tools/icon_set.py. Icons by Phosphor, MIT licence.
import type { SVGProps } from 'react'

export type IconProps = Omit<SVGProps<SVGSVGElement>, 'ref'> & { size?: number | string; chosen?: boolean; solid?: boolean }
export type IconType = (props: IconProps) => React.JSX.Element

/** Bold lines. A chosen icon gets a soft area behind them, a solid one is filled. */
const icon = (move: string, line: string, area: string, full = line): IconType => {
  const Icon = ({ size = 24, chosen, solid, ...rest }: IconProps) => (
    <svg width={size} height={size} viewBox="0 0 256 256" fill="currentColor" aria-hidden data-move={move} {...rest}>
      <path d={area} className="icon-area" opacity={chosen && !solid ? 0.22 : 0} />
      <path d={solid ? full : line} />
    </svg>
  )
  return Icon
}

"""


def paths(folder: Path, kind: str, name: str) -> list:
    end = "" if kind == "regular" else f"-{kind}"
    return re.findall(r'<path d="([^"]+)"( opacity="0.2")?', (folder / kind / f"{name}{end}.svg")
                      .read_text(encoding="utf-8"))


def drawings(folder: Path, name: str) -> tuple:
    line = "".join(d for d, _soft in paths(folder, "bold", name))
    area = "".join(d for d, soft in paths(folder, "duotone", name) if soft)
    return line, area, "".join(d for d, _soft in paths(folder, "fill", name))


def main(folder: Path) -> None:
    app = {}
    for name, source in APP.items():
        line, area, solid = drawings(folder, source)
        app[name] = {"line": line, "area": area, **({"solid": solid} if name in SOLID else {})}
    (ROOT / "dash_app/assets/icons.json").write_text(
        json.dumps(app, indent=0) + "\n", encoding="utf-8", newline="\n")
    site = SITE_HEAD
    for name, source in SITE.items():
        line, area, solid = drawings(folder, source)
        parts = [MOVE.get(name, "grow"), line, area] + ([solid] if name in SOLID else [])
        site += f"export const {name} = /*#__PURE__*/ icon({', '.join(repr(p) for p in parts)})\n"
    (ROOT / "website/components/icons.tsx").write_text(site, encoding="utf-8", newline="\n")
    print(len(app), "for the app,", len(SITE), "for the website")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
