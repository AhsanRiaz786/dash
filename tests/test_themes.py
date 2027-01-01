"""Every colour pair of every theme can be read."""

import re
import zlib
from pathlib import Path

QML = Path(__file__).resolve().parents[1] / "dash_app" / "ui" / "qml" / "Dash"
# text on a surface needs 4.5, large text and controls need 3
PAIRS = [(ink, on, 4.5) for on in ("bg", "panel", "raised", "tray") for ink in ("ink", "soft", "faint", "brand", "bad")]
PAIRS += [("ink", "sunk", 4.5), ("soft", "sunk", 4.5), ("overBrand", "brand", 4.5), ("warmInk", "tint", 4.5), ("warmInk", "warmTint", 4.5),
          ("ink", "tint", 4.5), ("ink", "warmTint", 4.5), ("bad", "badTint", 4.5), ("good", "panel", 4.5), ("ink", "glow", 4.5), ("soft", "glow", 4.5),
          ("fieldInk", "field", 4.5), ("fieldSoft", "field", 4.5), ("hereInk", "here", 4.5), ("hereMark", "here", 3), ("pickedInk", "picked", 4.5), ("pickedMark", "picked", 3),
          ("heroInk", "hero", 4.5), ("heroSoft", "hero", 4.5), ("heroMark", "hero", 4.5),
          ("stageInk", "stage", 4.5), ("stageSoft", "stage", 4.5), ("stageDim", "stage", 4.5), ("stageMark", "stage", 3)]
BOLD = [("fieldInk", "moon", 4.5), ("stageSoft", "moon", 4.5), ("stageInk", "moon", 4.5), ("dot", "field", 3)]


def light(colour: str) -> float:
    parts = [int(colour[-6:][i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def looks() -> dict:
    """The colours of each theme, with the ones that follow from others filled in."""
    text = (QML / "Look.qml").read_text(encoding="utf-8")
    follow = dict(re.findall(r'property color (\w+): ("#\w+"|\w+)(?=;| *$| *//)', text, re.M))
    either = re.findall(r'property color (\w+): dark \? ("#\w+") : ("#\w+")', text)
    found = {}
    for name, body in re.findall(r"readonly property Look (\w+): Look \{(.*?)\n    \}", (QML / "Theme.qml").read_text(encoding="utf-8"), re.S):
        by_light = {key: dark if "dark: true" in body else bright for key, dark, bright in either}
        given = {**follow, **by_light, **dict(re.findall(r'(\w+): ("#\w+")', body))}

        def value(key: str) -> str:
            text = given[key]
            return text.strip('"') if text.startswith('"') else value(text)
        found[name] = {**{key: value(key) for key in given}, **{key: "true" if f"{key}: true" in body else "false" for key in ("bold", "dark")}}
    return found


def test_every_theme_can_be_read():
    faults = []
    for name, look in looks().items():
        for ink, on, least in PAIRS + (BOLD if look["bold"] == "true" else []):
            if ratio(look[ink], look[on]) < least:
                faults.append(f"{name}: {ink} on {on} is {ratio(look[ink], look[on]):.2f}, needs {least}")
    assert not faults, "\n".join(faults)


def test_a_chip_that_is_not_chosen_can_be_read():
    """Its ground is a thin veil, so the colour below it counts too."""
    faults = []
    for name, look in looks().items():
        veil, share = ("#FFFFFF", 0.06) if look["dark"] == "true" else (look["chipHue"], 0.08) if look["bold"] == "true" else ("#000000", 0.04)
        for ground in ("bg", "panel", "raised", "tray", "hero") if look["dark"] == "true" else ("bg", "panel", "raised", "tray"):
            mixed = "#" + "".join(f"{round(int(veil[i:i + 2], 16) * share + int(look[ground][-6:][i - 1:i + 1], 16) * (1 - share)):02x}" for i in (1, 3, 5))
            for ink, least in (("ink", 4.5), ("soft", 3)):
                if ratio(look[ink], mixed) < least:
                    faults.append(f"{name}: {ink} on a chip on {ground} is {ratio(look[ink], mixed):.2f}, needs {least}")
    assert not faults, "\n".join(faults)


def test_every_drawn_light_is_there():
    """Each shader is compiled, used, and found from the file that names it."""
    pages, used = QML.parent, set()
    for file in pages.rglob("*.qml"):
        text = file.read_text(encoding="utf-8")
        names = re.findall(r'"([\w./]*shaders/\w+\.(?:frag|vert)\.qsb)"', text)
        for name in names:
            found = (file.parent / name).resolve()
            assert found.exists(), f"{file.name} asks for {name}"
            used.add(found)
        if re.search(r"^ShaderEffect \{", text, re.M):  # otherwise looked for next to whoever uses the piece
            assert names and text.count('Qt.resolvedUrl("shaders/') == len(names), file.name
    sources = [one for kind in ("*.frag", "*.vert") for one in pages.rglob(kind)]
    assert sources and used == {one.with_name(one.name + ".qsb").resolve() for one in sources}


def test_every_piece_is_listed_and_there():
    listed = re.findall(r"^(?:singleton )?(\w+) [\d.]+ (\w+\.qml)$", (QML / "qmldir").read_text(encoding="utf-8"), re.M)
    assert {file for _name, file in listed} == {file.name for file in QML.glob("*.qml")}


def test_no_light_is_compiled_while_a_person_waits():
    # Windows would compile the shader of the voice glow the moment a voice is first heard, and stand still for it.
    files = list(QML.parent.rglob("*.qsb"))
    late = [file.name for file in files if b"DXBC" not in zlib.decompress(file.read_bytes()[4:])]
    assert files and not late, f"Run scripts/build_shaders.py on Windows: {late}"


def blend(under: str, over: str, share: float) -> str:
    pairs = zip(*([int(colour[-6:][i:i + 2], 16) for i in (0, 2, 4)] for colour in (under, over)))
    return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in pairs)


def test_glass_can_be_read_over_every_drop():
    """The colour behind glass keeps changing, so the worst one counts, on the glass and beside it."""
    source = (QML / "Glass.qml").read_text(encoding="utf-8")
    dark, bright = map(float, re.search(r"real much: root\.pal\.dark \? ([\d.]+) : ([\d.]+)", source).groups())
    clear = {}      # the least colour each surface keeps while it is glass
    for file in QML.parent.rglob("*.qml"):
        for on, shares in re.findall(r"Glass \{[^\n]*?color: Theme\.c\.(\w+); much: ([^;}]+)", file.read_text(encoding="utf-8")):
            clear[on] = min([clear.get(on, 1.0), *map(float, re.findall(r"0\.\d+", shares))])
    assert {"tray", "raised", "sunk"} <= set(clear), clear
    clear["panel"] = float(re.search(r"property real much: ([\d.]+)", source).group(1))
    faults = []
    for name in ("glassDay", "glassNight"):
        look = looks()[name]
        for drop in ("lightOne", "lightTwo", "lightThree"):
            behind = blend(look["bg"], look[drop], dark if look["dark"] == "true" else bright)
            for on, share in {"bg": 0, **clear}.items():
                for ink in ("ink", "soft", "faint"):
                    got = ratio(look[ink], blend(behind, look[on], share))
                    if got < 4.5:
                        faults.append(f"{name}: {ink} on {on} over {drop} is {got:.2f}")
    assert not faults, "\n".join(faults)


def test_opengl_finds_every_value_of_a_shader():
    """The compiler quietly renames what OpenGL keeps for itself, such as "all". Qt then can't set it, and it stays 0."""
    for file in QML.parent.rglob("*.qsb"):
        source = re.sub(r"//[^\n]*", "", file.with_suffix("").read_text(encoding="utf-8"))
        block = re.search(r"uniform\s+\w+\s*\{(.*?)\}", source, re.S)
        if not block:
            continue
        names = re.findall(r"(\w+)(?:\[\w+\])?\s*;", block[1])
        made = re.findall(rb"#version (?:100|120|150).*?(?=#version|\Z)", zlib.decompress(file.read_bytes()[4:]), re.S)
        assert len(made) == 3, file.name
        for one in made:
            given = re.search(r"struct \w+\s*\{(.*?)\}", one.decode("latin-1"), re.S)
            assert re.findall(r"(\w+)(?:\[\w+\])?\s*;", given[1]) == names, file.name
