"""The puff: Dash's character and mark, drawn from circles. One drawing serves every size.

Everything sits on a board of 256 units. The body leans to the right, the down trails left.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

INK, HOT, PEACH, CREAM = "#2B130A", "#FF6A2B", "#FFB893", "#FFF5EC"
CX, CY = 150, 130               # the middle of the body
FX, FY = CX + 13, CY + 1        # the middle of the face
Ball = Tuple[float, float, float]


def _pair(a: Ball, b: Ball) -> str:
    """The outline round two circles."""
    (x0, y0, r0), (x1, y1, r1) = a, b
    turn = math.atan2(y1 - y0, x1 - x0)
    side = math.acos(max(-1.0, min(1.0, (r0 - r1) / math.hypot(x1 - x0, y1 - y0))))

    def at(x: float, y: float, r: float, angle: float) -> str:
        return f"{x + r * math.cos(angle):.1f} {y + r * math.sin(angle):.1f}"

    return (f"M{at(x0, y0, r0, turn + side)}A{r0:.1f} {r0:.1f} 0 1 1 {at(x0, y0, r0, turn - side)}"
            f"L{at(x1, y1, r1, turn - side)}A{r1:.1f} {r1:.1f} 0 0 1 {at(x1, y1, r1, turn + side)}Z")


def _lock(start: Ball, bend: Tuple[float, float], end: Ball, pieces: int = 12) -> List[Ball]:
    balls = []
    for step in range(pieces + 1):
        u = step / pieces
        balls.append((
            (1 - u) ** 2 * start[0] + 2 * u * (1 - u) * bend[0] + u * u * end[0],
            (1 - u) ** 2 * start[1] + 2 * u * (1 - u) * bend[1] + u * u * end[1],
            start[2] + (end[2] - start[2]) * u ** 0.72))
    return balls


def _wisp(start: Ball, bend: Tuple[float, float], end: Ball, pieces: int = 12) -> str:
    """A lock of down that thins out along a bend."""
    balls = _lock(start, bend, end, pieces)
    return "".join(_pair(a, b) for a, b in zip(balls, balls[1:]))


def _ball(x: float, y: float, r: float) -> str:
    return f"M{x + r:.1f} {y:.1f}A{r} {r} 0 1 1 {x - r:.1f} {y:.1f}A{r} {r} 0 1 1 {x + r:.1f} {y:.1f}Z"


def _cloud(x: float, y: float, reach: float, bump: float, count: int, turn: float,
           uneven: Tuple[float, ...] = (0,), blown: float = 0) -> List[Ball]:
    balls = [(x, y, reach)]
    for number in range(count):
        angle = turn + 2 * math.pi * number / count
        size = bump + uneven[number % len(uneven)]
        out = reach - bump * 0.42 + max(0.0, -math.cos(angle)) * blown
        balls.append((x + out * math.cos(angle), y + out * math.sin(angle), size))
    return balls


def _fluff(x: float, y: float, reach: float, bump: float, count: int, turn: float,
           uneven: Tuple[float, ...] = (0,), blown: float = 0) -> str:
    """A ball with a ring of soft bumps."""
    return "".join(_ball(*one) for one in _cloud(x, y, reach, bump, count, turn, uneven, blown))


def _shape(path: str, colour: str) -> str:
    return f'<path d="{path}" fill="{colour}"/>'


_MIDDLE = ((100, 126, 40), (48, 104), (8, 121, 8))
_SIDES = (((112, 84, 31), (72, 60), (40, 79, 7)), ((112, 166, 31), (78, 152), (50, 164, 7)))
_OUTER = (CX, CY, 78, 32, 11, 0.18, (0, 3, -3, 2, -1), 4)
_INNER = (CX + 4, CY, 68, 22, 12, 0.42, (0, 2, -2), 2)
_HEART = (CX + 7, CY, 62, 18, 12, 0.16, (0, 1.5, -1.5))

SHAPES: Dict[str, Tuple[str, str]] = {
    "middle": (_wisp(*_MIDDLE), HOT),
    "sides": ("".join(_wisp(*one) for one in _SIDES), HOT),
    "outer": (_fluff(*_OUTER), HOT),
    "inner": (_fluff(*_INNER), PEACH),
    "heart": (_fluff(*_HEART), CREAM),
    "plain": (_fluff(CX + 5, CY, 69, 19, 9, 0.2), CREAM),
    # From 16 to 32 pixels the trail is only noise, so the body stands alone in the middle.
    "small": (_fluff(127, 128, 104, 28, 13, 0.2, (0, 5, -4, 3, -2)), HOT),
    "small-heart": (_ball(133, 128, 85), CREAM),
}
# The same pieces as balls, for the light that falls on them.
BALLS: Dict[str, List[Ball]] = {
    "middle": _lock(*_MIDDLE, 40), "sides": [ball for one in _SIDES for ball in _lock(*one, 30)],
    "outer": _cloud(*_OUTER), "inner": _cloud(*_INNER), "heart": _cloud(*_HEART),
}


def board(inside: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">{inside}</svg>'


def layer(name: str, colour: str = "") -> str:
    """One piece of the puff by itself, for a window that moves the pieces.

    A name that ends in "-rim" gives the same piece in cream and a little larger, to stand behind it.
    """
    if name.endswith("-rim"):
        return board(f'<path d="{SHAPES[name[:-4]][0]}" fill="{CREAM}" stroke="{CREAM}" '
                     f'stroke-width="15" stroke-linejoin="round"/>').replace(
                         'viewBox="0 0 256 256"', 'viewBox="-16 -16 288 288"')
    path, own = SHAPES[name]
    return board(_shape(path, colour or own))


def _face(wide: float, tall: float, apart: float, shine: float, smile: Tuple[float, ...]) -> str:
    half, below, drop, thick = smile
    eyes = "".join(
        f'<ellipse cx="{x}" cy="{FY}" rx="{wide}" ry="{tall}" fill="{INK}"/>'
        f'<circle cx="{x + 3.8}" cy="{FY - 5.6}" r="{shine}" fill="#FFFFFF"/>'
        for x in (FX - apart, FX + apart))
    return (f'{eyes}<path d="M{FX - half} {FY + below}Q{FX} {FY + below + drop} {FX + half} '
            f'{FY + below}" fill="none" stroke="{INK}" stroke-width="{thick}" '
            f'stroke-linecap="round"/>')


def small(side: int, down: str = HOT, eyes: str = INK, heart: str = CREAM) -> str:
    """The puff without its trail, for up to 32 pixels. The smallest has only its eyes."""
    wide, tall, y = (17, 29, 128) if side <= 20 else (15, 22, 118)
    face = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{wide}" ry="{tall}" fill="{eyes}"/>'
                   for x in (137 - 36, 137 + 36))
    if side > 20:
        face += (f'<path d="M121 152Q137 168 153 152" fill="none" stroke="{eyes}" '
                 'stroke-width="10" stroke-linecap="round"/>')
    return board(_shape(SHAPES["small"][0], down) + _shape(SHAPES["small-heart"][0], heart) + face)


def mark(side: int, down: str = HOT, eyes: str = INK, heart: str = CREAM) -> str:
    """The puff at rest. Up to 32 pixels it goes without its trail, and up to 48 with fewer pieces."""
    if side <= 32:
        return small(side, down, eyes, heart)
    trail = _shape(SHAPES["middle"][0] + SHAPES["sides"][0], down) + _shape(SHAPES["outer"][0], down)
    if side <= 48:
        return board(trail + _shape(SHAPES["plain"][0], heart) + _face(13.5, 18, 28, 4.3, (13, 20, 15, 7.5)))
    return board(trail + _shape(SHAPES["inner"][0], PEACH if down == HOT else "#CFC7C1") + _shape(*SHAPES["heart"])
                 + _face(11.6, 15.4, 26, 3.5, (11, 18, 13, 5)))
