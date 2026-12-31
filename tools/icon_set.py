"""Builds the icon set of the app and the website from a folder of drawings.

    python tools/icon_set.py app <folder>       thin lines in one colour (assets/icons.json)
    python tools/icon_set.py site <folder>      lines over a second tone (website/components/icons.tsx, app/icons.css)

NOTICES.txt says where the drawings come from. Every icon keeps its separate strokes, so each part can move
by itself: the clapper of the bell swings late, the hand of the clock goes round. The tables below say
which part does what.
"""

import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QByteArray
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent

# The app: thin round lines in one colour. The name in the app, and the drawing where that has another name.
APP = {name: name for name in """
play pause square mic mic-off volume-2 monitor key-round eye eye-off check x chevron-right chevron-left chevron-down chevron-up copy
refresh-cw trash-2 search file-text upload settings history messages-square audio-lines keyboard panel-top info star download
external-link lock pin pin-off triangle-alert wifi-off clock user-round code briefcase headphones sliders-horizontal sun moon list
pencil plus minus corner-down-left scan crop mouse-pointer-2 folder rotate-ccw hand power zap gauge laptop cpu message-circle move
ear type scale plug timer hard-drive megaphone lightbulb bug heart list-checks panel-left""".split()} | {
    "shield": "shield-check", "users": "users-round", "align-left": "text-align-start", "circle-help": "circle-question-mark",
    "more": "ellipsis", "window-small": "picture-in-picture-2", "window-full": "maximize",
}
# These fill up when they are chosen.
FULL = {"star", "heart", "pin", "play", "square"}
# part numbers : motion @ the point it turns around, as in MOVES below. Without an entry the whole icon grows a little.
APP_MOVES = {
    "play": "all:right", "pause": "0:bar 1:bar", "mic": "2:grow", "mic-off": "4:draw", "volume-2": "1,2:pulse", "monitor": "1,2:draw",
    "key-round": "all:hit@176,80", "eye": "all:blink", "eye-off": "3:draw", "check": "all:draw", "x": "all:turn90", "chevron-right": "all:right",
    "chevron-left": "all:left", "chevron-down": "all:down", "chevron-up": "all:up", "copy": "0:se 1:nw", "refresh-cw": "all:turn180@128,128",
    "search": "all:look", "file-text": "2-4:draw", "upload": "0,1:lift", "settings": "all:turn60@128,128",
    "messages-square": "0:nw 1:se", "audio-lines": "all:bar", "keyboard": "0-7:pulse", "panel-top": "1:draw", "shield-check": "1:draw",
    "info": "1,2:up", "star": "all:turn72@128,133", "download": "0,2:drop", "external-link": "0,1:leave", "lock": "1:up", "pin": "all:poke",
    "pin-off": "2:draw", "triangle-alert": "all:shake", "wifi-off": "6:draw", "clock": "1:turn360@128,128", "user-round": "0:up",
    "code": "0:right 1:left", "briefcase": "0:up", "users-round": "2:up", "headphones": "all:up", "sun": "all:turn45@128,128",
    "moon": "all:tilt", "list": "0-2:pop 3-5:draw", "text-align-start": "all:draw", "pencil": "all:write", "plus": "all:turn90",
    "minus": "all:draw", "corner-down-left": "all:left", "scan": "0:nw 1:ne 2:se 3:sw", "crop": "0:sw 1:ne", "mouse-pointer-2": "all:press",
    "folder": "all:up", "rotate-ccw": "all:turn-360@128,128", "circle-question-mark": "1,2:draw", "hand": "all:swing@128,224", "power": "0:draw",
    "zap": "all:flash", "gauge": "0:needle@bl", "laptop": "1:draw", "cpu": "12,13:grow 0-11:pulse", "message-circle": "all:tilt",
    "ear": "1:draw", "type": "all:up", "scale": "1:down 3:up 2:tilt", "plug": "all:tilt", "timer": "1:turn360@128,149 0:down",
    "hard-drive": "0,3:pulse", "megaphone": "all:shake", "lightbulb": "1,2:draw", "bug": "all:shake", "heart": "all:beat",
    "list-checks": "3,4:draw", "ellipsis": "2:up 0:up 1:up", "panel-left": "1:left", "picture-in-picture-2": "1:se",
    "maximize": "0:nw 1:ne 2:sw 3:se", "history": "0-2:turn-360@128,128", "trash-2": "3,4:lid@216,64",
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
# Without a body there is nothing to fill: these are lines only.
LINES = set("check x plus minus list list-bullets list-checks text-align-left corners-out shuffle waveform "
            "download-simple upload-simple crop code selection text-t".split())
# Parts the source draws as an outline that are full here (b), full and dark (k), or a line in the second tone (a).
KINDS = {
    "folder": "0:b", "file-text": "0:b", "file-x": "0:b", "megaphone": "0:k 1:b", "chats": "0:b 1:k", "pencil-simple": "0:b",
    "speaker-high": "0:b 1:k", "copy": "1:b 0:k", "briefcase": "1:b", "users": "2:b 3:a", "video-camera": "1:k",
    "download-simple": "1:a", "upload-simple": "1:a", "waveform": "1,3:a", "list-checks": "3-5:a", "list-bullets": "3-5:t",
    "text-align-left": "1,3:a", "list": "0:a", "code": "2:a", "crop": "1,2:a", "text-t": "0:a", "shuffle": "1,3,4:a",
    "corners-out": "2,3:a", "selection": "0-7:a", "user": "1:l", "calendar-dots": "0:b", "calendar-plus": "0:b", "package": "2:b",
    "microphone": "0:b", "plugs": "2,6:l", "paper-plane-right": "1:b", "handshake": "0:l",
}
LOGOS = {"microsoft-teams-logo", "slack-logo", "discord-logo", "whatsapp-logo"}  # as their owners draw them

# How a part can move: moments between 0 and 1, and what is different there. x, y in units of 256, r in degrees.
MOTIONS = {
    "drop": (560, {.42: {"y": 90, "o": 0}, .43: {"y": -90, "o": 0}}),
    "lift": (560, {.42: {"y": -90, "o": 0}, .43: {"y": 90, "o": 0}}),
    "fly": (620, {.2: {"x": -18}, .5: {"x": 150, "o": 0}, .51: {"x": -120, "o": 0}}),
    "leave": (560, {.42: {"x": 60, "y": -60, "o": 0}, .43: {"x": -50, "y": 50, "o": 0}}),
    "right": (480, {.4: {"x": 24}}), "left": (480, {.4: {"x": -24}}),
    "up": (480, {.4: {"y": -22}}), "down": (480, {.4: {"y": 22}}),
    "ne": (480, {.4: {"x": 16, "y": -16}}), "nw": (480, {.4: {"x": -16, "y": -16}}),
    "se": (480, {.4: {"x": 16, "y": 16}}), "sw": (480, {.4: {"x": -16, "y": 16}}),
    "swing": (820, {.18: {"r": 17}, .42: {"r": -13}, .66: {"r": 8}, .85: {"r": -4}}),
    "clap": (820, {.26: {"r": -9}, .5: {"r": 22}, .74: {"r": -14}, .9: {"r": 5}}),
    "tilt": (560, {.35: {"r": -15}, .7: {"r": 6}}),
    "shake": (560, {.15: {"r": -10}, .35: {"r": 9}, .55: {"r": -7}, .75: {"r": 4}}),
    "hit": (600, {.35: {"r": 24}, .6: {"r": -12}, .8: {"r": 4}}),
    "lid": (680, {.3: {"y": -20, "r": 14}, .65: {"y": -20, "r": 14}}),
    "needle": (760, {.3: {"r": -48}, .7: {"r": 16}, .86: {"r": -6}}),
    "pop": (420, {0: {"s": .2, "o": 0}, .65: {"s": 1.22}}),
    "grow": (460, {.4: {"s": 1.16}}),
    "beat": (680, {.2: {"s": 1.2}, .4: {"s": .95}, .6: {"s": 1.12}}),
    "press": (460, {.4: {"x": -16, "y": -16, "s": .9}}),
    "poke": (560, {.35: {"x": 20, "y": -20}, .65: {"x": -8, "y": 8}}),
    "write": (720, {.2: {"x": -16, "y": 10, "r": -5}, .45: {"x": 12, "y": 2, "r": 4}, .7: {"x": -8, "y": 8, "r": -3}}),
    "look": (760, {.3: {"x": -18, "y": -10, "r": -8}, .65: {"x": 14, "y": 8, "r": 6}}),
    "blink": (420, {.45: {"h": .08}}),
    "bar": (620, {.35: {"h": .4}, .7: {"h": 1.2}}),
    "flap": (520, {.4: {"w": .8}}),
    "pulse": (560, {0: {"o": .1}, .5: {"o": 1}}),
    "flash": (520, {.15: {"o": .15}, .3: {"o": 1}, .45: {"o": .3}, .6: {"o": 1}}),
    "draw": (460, {}),
    **{f"turn{by}": (620, {1: {"r": by}}) for by in (45, 60, 72, 90, 180, 360, -360)},
}
# part numbers : motion @ the point it turns around, which is otherwise the middle of all parts named together.
MOVES = {
    "app-window": "1,2:pop", "arrow-bend-up-left": "all:left", "arrow-counter-clockwise": "all:turn-360@#1",
    "arrow-elbow-down-left": "all:left", "arrow-square-out": "0,1:leave", "arrow-up": "all:lift",
    "arrows-clockwise": "all:turn180@128,128", "arrows-horizontal": "0:left 1:right",
    "arrows-out-cardinal": "0,3:down 1,2:up 4,7:left 5,6:right", "bell": "1:swing@128,24 0:clap@128,24",
    "bell-ringing": "3:swing@128,24 0:clap@128,24 1,2:pulse", "binoculars": "all:look", "book-open": "all:flap",
    "briefcase": "2:up", "bug": "all:shake", "calendar-dots": "1,2:up 4-8:pop", "calendar-plus": "1,2:up 4,5:turn90",
    "caret-double-down": "all:down", "caret-down": "all:down", "caret-left": "all:left", "caret-right": "all:right",
    "caret-up": "all:up", "chalkboard-teacher": "0:grow", "chat-circle": "all:tilt", "chat-circle-text": "1,2:draw",
    "chats": "0:nw 1:se", "check": "all:draw", "check-circle": "0:draw", "clock": "1:turn360@#0",
    "clock-counter-clockwise": "1,2:turn-360@#2", "cloud": "all:right", "code": "0:left 1:right", "copy": "0:ne 1:sw",
    "corners-out": "0:ne 1:sw 2:se 3:nw", "cpu": "0:grow 2-9:pulse", "crop": "0,1:sw 2,3:ne", "cursor": "all:press",
    "cursor-click": "4:press 0-3:pop", "download-simple": "0,2:drop", "ear": "1:draw", "eye": "all:blink",
    "eye-slash": "0:draw", "file-text": "2,3:draw", "file-x": "2,3:draw", "folder": "all:up", "gauge": "2:needle@bl",
    "gear-six": "all:turn60", "hammer": "all:hit@60,200", "hand": "all:swing@128,224", "handshake": "all:down",
    "hard-drive": "1:pop", "headphones": "all:up", "heart": "all:beat", "hourglass": "all:turn180", "info": "0,2:up",
    "key": "all:hit@168,92", "keyboard": "1-5:pulse", "laptop": "2:draw", "lightbulb": "0:down 2:draw",
    "lightning": "all:flash", "list": "all:draw", "list-bullets": "3-5:pop 0-2:draw", "list-checks": "3-5:draw",
    "lock-simple": "1:up", "magnifying-glass": "all:look", "megaphone": "all:shake", "microphone": "0:grow 2:draw",
    "microphone-slash": "1:draw", "minus": "all:draw", "monitor": "1:draw", "monitor-arrow-up": "2,3:lift",
    "moon": "all:tilt", "package": "all:up", "paper-plane-right": "all:fly", "pause": "0:bar 1:bar",
    "pencil-simple": "all:write", "phone-slash": "0:draw", "play": "all:right", "plugs": "all:tilt", "plus": "all:turn90",
    "power": "0:draw", "prohibit": "0:draw", "push-pin": "all:poke", "push-pin-slash": "1:draw", "question": "1:draw",
    "scales": "2:tilt 3:down 4:up", "scan": "0:ne 1:sw 2:se 3:nw 4:pop", "seal-check": "0:turn45 1:draw",
    "selection": "all:pulse", "shield-check": "1:draw", "shield-warning": "0,1:up", "shuffle": "all:right",
    "sliders-horizontal": "0:right 1:left", "sparkle": "0:turn90 1-4:pop", "speaker-high": "2,3:pulse",
    "speaker-slash": "0:draw", "star": "all:turn72@128,137", "subtitles": "1-4:draw", "subtitles-slash": "1:draw",
    "sun": "all:turn45", "target": "0:draw 1,2:grow", "text-align-left": "all:draw", "text-t": "all:up",
    "timer": "1:turn360@#0 2:down", "trash": "0,4:lid@216,56", "tray": "1:down", "upload-simple": "0,2:lift",
    "user": "0:up", "users": "2:up 3:up", "video-camera": "1:right", "warning": "all:shake", "warning-circle": "all:shake",
    "waveform": "all:bar", "wifi-high": "all:pulse", "wifi-slash": "0:draw", "x": "all:turn90",
}
NUMBER = r"-?\d*\.?\d+"
STAGGER = {"pop", "draw", "pulse", "bar"}


def as_path(tag: str, of: dict) -> str:
    n = lambda key: float(of.get(key, 0))
    if tag == "path":
        return of["d"]
    if tag == "line":
        return f"M{n('x1'):g},{n('y1'):g}L{n('x2'):g},{n('y2'):g}"
    if tag in ("polyline", "polygon"):
        spots = re.findall(NUMBER, of["points"])
        return "M" + "L".join(f"{x},{y}" for x, y in zip(spots[::2], spots[1::2])) + ("Z" if tag == "polygon" else "")
    if tag == "rect":
        x, y, w, h, r = n("x"), n("y"), n("width"), n("height"), n("rx")
        return (f"M{x + r:g},{y:g}h{w - 2 * r:g}a{r:g},{r:g},0,0,1,{r:g},{r:g}v{h - 2 * r:g}a{r:g},{r:g},0,0,1,-{r:g},{r:g}"
               f"h-{w - 2 * r:g}a{r:g},{r:g},0,0,1,-{r:g},-{r:g}v-{h - 2 * r:g}a{r:g},{r:g},0,0,1,{r:g},-{r:g}Z")
    rx, ry = n("r") or n("rx"), n("r") or n("ry")
    return f"M{n('cx') - rx:g},{n('cy'):g}a{rx:g},{ry:g},0,1,1,{2 * rx:g},0a{rx:g},{ry:g},0,1,1,-{2 * rx:g},0Z"


def turned(d: str, how: str) -> str:
    """Puts a rotation or a matrix into the drawing itself."""
    if not how:
        return d
    from PySide6.QtGui import QTransform
    matrix, angle, out, here = QTransform(), 0.0, "", (0.0, 0.0)
    for what, words in re.findall(r"(\w+)\(([^)]*)\)", how):
        n = [float(v) for v in re.findall(NUMBER, words)]
        if what == "translate":
            matrix.translate(n[0], (n + [0])[1])
        elif what == "rotate":
            x, y = (n[1:] + [0, 0])[:2]
            matrix.translate(x, y).rotate(n[0]).translate(-x, -y)
            angle += n[0]
        else:
            raise SystemExit(f"{what} is not known here")
    for letter, numbers in re.findall(r"([a-zA-Z])([^a-zA-Z]*)", d):
        n = [float(v) for v in re.findall(NUMBER, numbers)]
        move = lambda x, y: matrix.map(x, y)
        if letter in "ML":
            here = (n[0], n[1])
            if len(n) > 2:
                raise SystemExit(f"a turned {letter} with more points: {d}")
        elif letter == "l":
            here = (here[0] + n[0], here[1] + n[1])
        elif letter in "hv":
            here = (here[0] + n[0], here[1]) if letter == "h" else (here[0], here[1] + n[0])
        elif letter == "a":
            here = (here[0] + n[5], here[1] + n[6])
            x, y = move(*here)
            out += f"A{n[0]:g},{n[1]:g},{n[2] + angle:g},{n[3]:g},{n[4]:g},{x:.2f},{y:.2f}"
            continue
        elif letter in "zZ":
            out += "Z"
            continue
        else:
            raise SystemExit(f"a turned {letter}: {d}")
        x, y = move(*here)
        out += f"{'M' if letter == 'M' else 'L'}{x:.2f},{y:.2f}"
    return out


def larger(d: str, by: float) -> str:
    """The same drawing on a larger board. The flags of an arc may stand without a space between them."""
    size = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7, "z": 0}
    out = ""
    for letter, rest in re.findall(r"([a-zA-Z])([^a-zA-Z]*)", d):
        found, place = [], 0
        while rest.strip(" ,\n"):
            flag = letter in "aA" and place % 7 in (3, 4)
            one = re.match(r"[\s,]*([01])" if flag else rf"[\s,]*({NUMBER})", rest)
            keep = letter in "aA" and place % 7 in (2, 3, 4)
            found.append(one[1] if keep else f"{float(one[1]) * by:.2f}".rstrip("0").rstrip("."))
            rest, place = rest[one.end():], place + 1
        if size[letter.lower()] and len(found) % size[letter.lower()]:
            raise SystemExit(f"{letter} has {len(found)} numbers: {d}")
        out += letter + " ".join(found)
    return out


def box(d: str) -> tuple:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><path id="a" d="{d}"/></svg>'
    r = QSvgRenderer(QByteArray(svg.encode())).boundsOnElement("a")
    return r.left(), r.top(), r.right(), r.bottom()


def around(boxes: list) -> tuple:
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def alike(a: tuple, b: tuple) -> float:
    wide = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    high = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    size = lambda one: (one[2] - one[0]) * (one[3] - one[1])
    return wide * high / max(1, size(a) + size(b) - wide * high)


def numbers(which: str, count: int) -> list:
    if which == "all":
        return list(range(count))
    return [n for one in which.split(",") for n in range(int(one.split("-")[0]), int(one.split("-")[-1]) + 1)]


def placed(strokes: list, moves: str) -> tuple:
    """The box of every part, and how each one moves: motion, the point it turns around, its turn in the row."""
    boxes, done = [box(d) for _, d in strokes], {}
    for group in moves.split():
        which, motion = group.split(":")
        motion, _, at = motion.partition("@")
        chosen = numbers(which, len(strokes))
        whole = around([boxes[n] for n in chosen])
        for order, n in enumerate(chosen):
            b = boxes[n] if motion in STAGGER else whole
            spot = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
            if at == "bl":
                spot = (b[0], b[3])
            elif at.startswith("#"):
                c = boxes[int(at[1:])]
                spot = ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
            elif at:
                spot = tuple(float(v) for v in at.split(","))
            done[n] = [motion, round(spot[0]), round(spot[1]), order if motion in STAGGER else 0]
    return boxes, done


def lines(folder: Path, name: str, called: str) -> list:
    """The parts of an icon of the app: lines (l), and those that fill up when it is chosen (f)."""
    text = (folder / f"{name}.svg").read_text(encoding="utf-8")
    drawn = [as_path(tag, dict(re.findall(r'([\w-]+)="([^"]*)"', words))) for tag, words in re.findall(r"<(path|line|polyline|polygon|circle|rect|ellipse)\b([^>]*)/>", text)]
    strokes = [["f" if called in FULL else "l", larger(d, 256 / 24)] for d in drawn]
    done = placed(strokes, APP_MOVES.get(name, "all:grow"))[1]
    return [[*one, *done.get(n, ["", 0, 0, 0])] for n, one in enumerate(strokes)]


def parts(folder: Path, name: str) -> list:
    """[kind, drawing, motion, x, y, turn in the row] for each part. See KINDS; t is a ground, l a line, d a dot, s a logo."""
    if name in LOGOS:
        text = (folder / f"assets/fill/{name}-fill.svg").read_text(encoding="utf-8")
        return [["s", "".join(re.findall(r'<path d="([^"]+)"', text)), "grow", 128, 128, 0]]
    kind = "bold" if name in LINES or name.startswith(("arrow", "caret")) else "duotone"
    text = (folder / f"raw/{kind}/{name}-{kind}.svg").read_text(encoding="utf-8")
    tones, strokes = [], []
    for tag, words in re.findall(r"<(path|line|polyline|polygon|circle|rect|ellipse)\b([^>]*)/>", text)[1:]:
        of = dict(re.findall(r'([\w-]+)="([^"]*)"', words))
        (tones if "opacity" in of else strokes).append(["l" if "stroke" in of else "t" if "opacity" in of else "d", turned(as_path(tag, of), of.get("transform", ""))])
    boxes, done = placed(strokes, MOVES.get(name, "all:grow"))
    every = len(done) == len(strokes) and len({tuple(one) for one in done.values()}) == 1
    out = []
    for kind_, d in tones:  # the second tone goes along with the line around it
        near = max(range(len(strokes)), key=lambda n: alike(box(d), boxes[n]))
        if alike(box(d), boxes[near]) > .78 and strokes[near][0] == "l":
            strokes[near][0] = "b"  # line and ground are one full body, without a rim
            continue
        goes = done.get(near) if every or alike(box(d), boxes[near]) > .6 else None
        out.append([kind_, d, *(goes if goes and goes[0] != "draw" else ["", 0, 0, 0])])
    for group in KINDS.get(name, "").split():
        which, new = group.split(":")
        for n in numbers(which, len(strokes)):
            strokes[n][0] = new
    out = [one for one in out if not any(alike(box(one[1]), boxes[n]) > .5 for n in range(len(strokes)) if strokes[n][0] in "bk")]
    drawn = [[*one, *done.get(n, ["", 0, 0, 0])] for n, one in enumerate(strokes)]
    # Full parts lie below, the dark ones under the bright ones, and the details on top.
    return sorted(out + drawn, key=lambda one: "kbt".find(one[0]) if one[0] in "kbt" else 3)


SITE_HEAD = """\
// Made by tools/icon_set.py. The licence is in NOTICES.txt.
import type { CSSProperties, SVGProps } from 'react'

export type IconProps = Omit<SVGProps<SVGSVGElement>, 'ref'> & { size?: number | string; solid?: boolean }
export type IconType = (props: IconProps) => React.JSX.Element
type Part = [kind: string, d: string, move?: string, x?: number, y?: number, turn?: number]

/** Lines over a second tone. Each part has its own movement, see app/icons.css. */
const icon = (...parts: Part[]): IconType => {
  const Icon = ({ size = 24, solid, ...rest }: IconProps) => (
    <svg width={size} height={size} viewBox="0 0 256 256" fill="none" strokeLinecap="round" strokeLinejoin="round" aria-hidden data-icon={solid ? 'solid' : ''} {...rest}>
      {parts.map(([kind, d, move, x, y, turn], i) => (
        <path key={i} d={d} className={`i-${kind}`} data-go={move} pathLength={move === 'draw' ? 1 : undefined}
          style={move ? { transformOrigin: `${x}px ${y}px`, '--n': turn || undefined } as CSSProperties : undefined} />
      ))}
    </svg>
  )
  return Icon
}

"""
CSS_HEAD = """\
/* Made by tools/icon_set.py: how the parts of an icon move when the pointer is on what it belongs to. */
"""


def moment(at: float, what: dict) -> str:
    steps = []
    if "x" in what or "y" in what:
        steps.append(f"translate({what.get('x', 0)}px, {what.get('y', 0)}px)")
    if "r" in what:
        steps.append(f"rotate({what['r']}deg)")
    if "s" in what or "w" in what or "h" in what:
        steps.append(f"scale({what.get('s', what.get('w', 1))}, {what.get('s', what.get('h', 1))})")
    words = [f"transform: {' '.join(steps)}"] if steps else []
    words += [f"opacity: {what['o']}"] if "o" in what else []
    return f"{at * 100:g}% {{ {'; '.join(words)} }}"


def styles(used: set) -> str:
    text = CSS_HEAD
    for name in sorted(used - {"draw"}):
        text += f"@keyframes i-{name} {{ {' '.join(moment(at, what) for at, what in MOTIONS[name][1].items())} }}\n"
    text += "@keyframes i-draw { from { stroke-dashoffset: 1; } }\n"
    text += "@media (hover: hover) and (prefers-reduced-motion: no-preference) {\n"
    text += "  :is(a, button, summary, label, [role='tab'], [role='menuitem'], [role='option'], [data-lively]):not(:disabled):hover {\n"
    for name in sorted(used):
        late = f" calc(var(--n, 0) * {90 if name == 'draw' else 55}ms)" if name in STAGGER else ""
        dash = " stroke-dasharray: 1;" if name == "draw" else ""
        text += f"    & [data-go='{name}'] {{{dash} animation: i-{name} {MOTIONS[name][0]}ms{late} cubic-bezier(.35, .1, .25, 1) backwards; }}\n"
    return text + "  }\n}\n"


def short(part: list) -> list:
    return part if part[2] else part[:2]


def for_app(folder: Path) -> None:
    app = {name: [short(part) for part in lines(folder, source, name)] for name, source in APP.items()}
    # The app moves pictures of the parts, so there a line arrives instead of being drawn.
    moves = {name: [time, {f"{at:g}": what for at, what in steps.items()}] for name, (time, steps) in {**MOTIONS, "draw": (380, {0: {"s": .3, "o": 0}, .7: {"s": 1.1}})}.items()}
    (ROOT / "dash_app/assets/icons.json").write_text(
        json.dumps({"icons": app, "moves": moves}, separators=(",", ":")).replace('],"', '],\n"') + "\n", encoding="utf-8", newline="\n")
    print(len(app), "for the app")


def for_site(folder: Path) -> None:
    site, used = SITE_HEAD, set()
    for name, source in SITE.items():
        drawn = [short(part) for part in parts(folder, source)]
        used |= {part[2] for part in drawn if len(part) > 2}
        site += f"export const {name} = /*#__PURE__*/ icon({', '.join(json.dumps(part) for part in drawn)})\n"
    (ROOT / "website/components/icons.tsx").write_text(site, encoding="utf-8", newline="\n")
    (ROOT / "website/app/icons.css").write_text(styles(used), encoding="utf-8", newline="\n")
    print(len(SITE), "for the website")


if __name__ == "__main__":
    {"app": for_app, "site": for_site}[sys.argv[1]](Path(sys.argv[2]))
