"""Builds the icon set of the app from a folder of drawings: thin lines in one colour.

    python tools/icon_set.py <folder>      writes dash_app/assets/icons.json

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

# The name in the app, and the drawing where that has another name.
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
# part numbers : motion @ the point it turns around, which is otherwise the middle of all
# parts named together. Without an entry the whole icon grows a little.
MOVES = {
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
    done = placed(strokes, MOVES.get(name, "all:grow"))[1]
    return [[*one, *done.get(n, ["", 0, 0, 0])] for n, one in enumerate(strokes)]


def short(part: list) -> list:
    return part if part[2] else part[:2]


def main(folder: Path) -> None:
    app = {name: [short(part) for part in lines(folder, source, name)] for name, source in APP.items()}
    # The app moves pictures of the parts, so there a line arrives instead of being drawn.
    moves = {name: [time, {f"{at:g}": what for at, what in steps.items()}] for name, (time, steps) in {**MOTIONS, "draw": (380, {0: {"s": .3, "o": 0}, .7: {"s": 1.1}})}.items()}
    (ROOT / "dash_app/assets/icons.json").write_text(
        json.dumps({"icons": app, "moves": moves}, separators=(",", ":")).replace('],"', '],\n"') + "\n", encoding="utf-8", newline="\n")
    print(len(app), "icons")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
