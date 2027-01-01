"""Make an answer safe to draw as Markdown: every character stays readable and nothing is fetched.

Only headings, lists, quotes, tables, rules, bold, italics and code between backticks mean something.
Everything else, such as `List<String>`, `2*3*4` or a picture's address, is shown the way it was written."""

from __future__ import annotations

import re
from typing import List

_HOLD, _END = "\ue000", "\ue001"  # stand for something that is finished, while the rest is worked on
_HELD = re.compile(f"{_HOLD}(\\d+){_END}")
_TICKS = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
_ESCAPED = re.compile(r"\\([*_`#<>|~\[\]])")
_LINK = re.compile(r"!?\[([^\[\]]*)\]\(\s*<?([^\s()<>]*(?:\([^\s()]*\)[^\s()<>]*)*)>?(?:\s+\"[^\"]*\")?\s*\)")
_BOLD = re.compile(r"(?<![\w*])\*\*(?!\s)((?:(?!\*\*(?!\*)).)+)(?<!\s)\*\*(?![\w*])")
_ITALIC = re.compile(r"(?<![\w*])\*([^\s*](?:[^*]*?[^\s*])?)\*(?![\w*])|(?<!\w)_([^\s_](?:[^_]*?[^\s_])?)_(?!\w)")
_SPECIAL = re.compile(r"([\\`*_\[\]<>&~|])")

_ZERO = "\u200b"  # nothing to see, and the mark behind it is an ordinary letter
_MANY = 400  # rows and list items that are drawn as such; what follows them is shown line by line

# What a line may begin with: quotes and list marks, then a heading.
_MARKS = re.compile(r"\s*(?:>\s+|[-*+]\s+|\d{1,9}[.)]\s+)")
_HEADING = re.compile(r"#{1,6}\s+")
_RULE = re.compile(r"\s*([-*_])(?:\s*\1){2,}\s*")
_UNDERLINE = re.compile(r"\s*(?:-+|=+)\s*")
_COLUMNS = re.compile(r"\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*")


def _code(text: str, table: bool) -> str:
    if table and "|" in text:  # a bar would begin a new cell, so there it is written as plain words
        return _SPECIAL.sub(r"\\\1", text)
    longest = max((len(run) for run in re.findall("`+", text)), default=0)
    fence = "`" * (longest + 1)
    space = " " if text[0] == "`" or text[-1] == "`" else ""
    return f"{fence}{space}{text}{space}{fence}"


def _inline(text: str, table: bool = False) -> str:
    held: List[str] = []

    def hold(finished: str) -> str:
        held.append(finished)
        return f"{_HOLD}{len(held) - 1}{_END}"

    def plain(one: str) -> str:
        return _SPECIAL.sub(r"\\\1", one)

    def link(match: "re.Match") -> str:
        words, address = match.groups()
        return f"{words} ({address})" if words and address and words != address else words or address

    def slanted(match: "re.Match") -> str:
        return f"{hold('*')}{match.group(1) or match.group(2)}{hold('*')}"

    text = text.replace(_HOLD, "").replace(_END, "")
    text = _TICKS.sub(lambda match: hold(_code(match.group(2), table)), text)
    text = _ESCAPED.sub(lambda match: hold("\\" + match.group(1)), text)
    text = _LINK.sub(link, text)
    text = _BOLD.sub(lambda match: f"{hold('**')}{match.group(1)}{hold('**')}", text)
    text = _ITALIC.sub(slanted, text)
    return _HELD.sub(lambda match: held[int(match.group(1))], plain(text))


def _cells(line: str) -> List[str]:
    """The cells of one row. A bar between backticks, or after a backslash, belongs to its cell."""
    kept: List[str] = []

    def keep(match: "re.Match") -> str:
        kept.append(match.group(0))
        return f"{_HOLD}{len(kept) - 1}{_END}"

    line = re.sub(r"\\\|", keep, _TICKS.sub(keep, line.replace(_HOLD, "").replace(_END, "")))
    cells = line.strip().removeprefix("|").removesuffix("|").split("|")
    return [_HELD.sub(lambda match: kept[int(match.group(1))], cell).strip() for cell in cells]


def _line(line: str, listed: bool) -> str:
    """One line: its marks as they are, and its words made safe."""
    line = line.expandtabs(4)
    room = len(line) - len(line.lstrip())
    marks, rest = "", line
    while (match := _MARKS.match(rest)) and marks.count(" ") < 9:
        marks += f"{match.group(0).strip()} "
        rest = rest[match.end():]
    heading = _HEADING.match(rest) if not marks or marks.strip(" >") == "" else None
    if heading:
        marks += f"{heading.group(0).strip()} "
        rest = rest[heading.end():]
    rest = rest.strip()
    words = _inline(rest)
    if _UNDERLINE.fullmatch(rest) or words[:1] in ("#", "+", "-") and not marks:
        words = f"\\{words}"  # would underline the line above, or begin a list
    elif _MARKS.match(rest):
        words = f"{_ZERO}{words}"  # stops deeper list nesting once the cap is reached
    # Four spaces without a list around them would turn the line into code.
    return " " * (room if marks and listed else min(room, 3)) + marks + words


def safe(text: str) -> str:
    # A carriage return alone ends a line as well, so nothing behind it may slip past.
    lines, out = text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), []
    at, listed, drawn = 0, False, 0
    while at < len(lines):
        line = lines[at]
        if drawn >= _MANY:  # a list of thousands would keep the window busy for seconds
            words = _inline(line.strip())
            out.append(f"{_ZERO}{words}  " if words else "")
            at += 1
            continue
        if "|" in line and at + 1 < len(lines) and "|" in lines[at + 1] and _COLUMNS.fullmatch(lines[at + 1]):
            head = _cells(line)
            out += ["", f"| {' | '.join(_inline(cell, True) for cell in head)} |", "|" + "---|" * len(head)]
            at += 2
            drawn += 2
            while at < len(lines) and "|" in lines[at] and drawn < _MANY:
                drawn += 1
                row = _cells(lines[at])
                row = row[:len(head) - 1] + [" | ".join(row[len(head) - 1:])]  # nothing is dropped
                out.append(f"| {' | '.join(_inline(cell, True) for cell in row)} |")
                at += 1
            out.append("")
            continue
        if _RULE.fullmatch(line):
            out += ["", "---", ""]
        elif not line.strip():
            out.append("")
        else:
            out.append(_line(line, listed))
            marked = bool(_MARKS.match(line))
            drawn += marked
            if drawn >= _MANY:
                out.append("")  # ends the list, so that the rest stands on its own
            listed = marked or listed and line[:1] in (" ", "\t")
        at += 1
    return "\n".join(out)
