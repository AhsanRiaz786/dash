"""Read the files people add and cut them into passages."""

from __future__ import annotations

import re
import unicodedata
import zipfile
from pathlib import Path
from typing import IO, Callable, List
from xml.parsers import expat

from dash_app.engine.errors import AnswerError

TEXT_TYPES = (".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".h",
              ".cpp", ".cs", ".go", ".rs", ".rb", ".php", ".sql", ".html", ".css", ".json", ".csv")
TYPES = (".pdf", ".docx") + TEXT_TYPES
_PLAIN = (".pdf", ".docx", ".txt", ".md", ".csv")
MAX_BYTES = 25 * 1024 * 1024
MOST_WORD = 20 * 1024 * 1024  # what the text of a Word file may weigh once it is unpacked
MOST_TEXT = 4_000_000         # characters, about a thousand pages
_SIZE = 700      # characters per passage
_OVERLAP = 90


_RESUME = re.compile(r"r[eé]sum[eé]|curriculum|lebenslauf|(?<![a-z])cv(?![a-z])", re.IGNORECASE)
_HEADINGS = {"experience", "work experience", "professional experience", "employment", "employment history",
             "education", "skills", "technical skills", "key skills", "certifications", "languages",
             "references", "profile", "summary", "projects", "achievements", "volunteering"}


def kind_of(name: str, text: str) -> str:
    """What a file most likely is: resume, notes or code. The person can change it."""
    if Path(name).suffix.lower() not in _PLAIN:
        return "code"
    if _RESUME.search(Path(name).stem):
        return "resume"
    lines = {line.strip(" :#*-_\t").lower() for line in text.splitlines()}
    return "resume" if len(lines & _HEADINGS) >= 3 else "notes"


class DocumentError(AnswerError):
    def __init__(self, message: str) -> None:
        super().__init__("document", message)


class Stopped(Exception):
    """The person pressed Stop while a file was being read."""


def check(path: Path) -> None:
    """Refuse what Dash could never read, before anything is copied or downloaded."""
    if path.suffix.lower() == ".doc":
        raise DocumentError("This is an older Word file. Save it as .docx or PDF, then add that one.")
    if path.suffix.lower() not in TYPES:
        raise DocumentError("Dash can read PDF, Word, text and code files, but not this kind.")
    try:
        size = path.stat().st_size
    except OSError as error:
        raise DocumentError("Dash can't find this file any more.") from error
    if size > MAX_BYTES:
        raise DocumentError("This file is over 25 MB. Try a smaller version.")
    if not size:
        raise DocumentError("This file is empty.")


def read_text(path: Path, on_progress: Callable[[float], None] = lambda part: None) -> str:
    """All the text in a file, or a DocumentError that says what to do.

    `on_progress` is called between pages and may raise Stopped."""
    check(path)
    kind = path.suffix.lower()
    try:
        if kind == ".pdf":
            text = _read_pdf(path, on_progress)
        elif kind == ".docx":
            text = _read_docx(path, on_progress)
        else:
            text = _read_plain(path)
    except (DocumentError, Stopped):
        raise
    except PermissionError as error:
        raise DocumentError("Another program is using this file. Close it there first.") from error
    except Exception as error:  # damaged files fail in many different ways
        raise DocumentError("Dash could not open this file. It may be damaged.") from error
    text = re.sub(r"[ \t]+", " ", text).replace("\x00", "")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) > MOST_TEXT:
        raise DocumentError("This file has more text than Dash can use. Add the part you need.")
    if len(text) < 20:
        raise DocumentError("No text found. If this is a scan, export it with text first.")
    return text


def _read_pdf(path: Path, on_progress: Callable[[float], None]) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    if reader.is_encrypted and not reader.decrypt(""):
        raise DocumentError("This PDF has a password. Save a copy without one.")
    count, pages = len(reader.pages), []
    for number, page in enumerate(reader.pages):
        on_progress(number / count)
        pages.append(page.extract_text() or "")
    return "\n\n".join(pages)


def _read_docx(path: Path, on_progress: Callable[[float], None]) -> str:
    parts: List[str] = []
    with zipfile.ZipFile(path) as archive:
        archive.getinfo("word/document.xml")
        names = [one for one in archive.namelist() if _PART.fullmatch(one)]
        whole, before = sum(archive.getinfo(one).file_size for one in names), 0
        if whole > MOST_WORD:
            raise DocumentError("This Word file is too large to read.")
        for name in sorted(names, key=lambda one: ("header" not in one, "footer" in one, one)):
            with archive.open(name) as part:
                text = _word_text(part, lambda read, begun=before: on_progress((begun + read) / whole)).strip()
            before += archive.getinfo(name).file_size
            if text and text not in parts:  # each section can repeat the same header
                parts.append(text)
    return "\n\n".join(parts)


_PART = re.compile(r"word/(document|header\d*|footer\d*)\.xml")
# By name only, because there are two families of Word files that spell the rest differently.
_MARKS = {"tab": "\t", "br": "\n", "cr": "\n"}
# Formatting, the copy of a text box for old versions, and where text was before it moved.
_SKIP = {"pPr", "rPr", "Fallback", "moveFrom"}


def _word_text(part: IO[bytes], on_read: Callable[[int], None]) -> str:
    """Piece by piece, so that Stop works at any moment and a huge file never lies in the memory."""
    out: List[str] = []
    hidden, words = 0, False

    def begins(name: str, _more: dict) -> None:
        nonlocal hidden, words
        name = name.rpartition("}")[2]
        hidden += name in _SKIP
        words = name == "t"

    def ends(name: str) -> None:
        nonlocal hidden, words
        name = name.rpartition("}")[2]
        words = False
        if name in _SKIP:
            hidden -= 1
        elif not hidden:
            out.append(_MARKS.get(name, "\n" if name == "p" else ""))

    def says(text: str) -> None:
        if words and not hidden:
            out.append(text)

    def refuse(*_declared: object) -> None:
        raise DocumentError("Dash could not open this file. It may be damaged.")

    reader = expat.ParserCreate(namespace_separator="}")
    reader.StartElementHandler, reader.EndElementHandler, reader.CharacterDataHandler = begins, ends, says
    # Word never declares anything of its own. Such a line can make a few letters unpack without end.
    reader.StartDoctypeDeclHandler = refuse
    while block := part.read(1 << 16):
        reader.Parse(block, False)
        on_read(part.tell())
    reader.Parse(b"", True)
    return "".join(out)


def _read_plain(path: Path) -> str:
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        encodings = ("utf-16",)
    else:
        encodings = ("utf-8-sig", "cp1252")
    text = ""
    for encoding in encodings:
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    text = text or data.decode("utf-8", errors="replace")
    odd = sum(1 for letter in text[:20_000] if letter == "\ufffd" or
              (not letter.isspace() and unicodedata.category(letter) in ("Cc", "Cn", "Cs")))
    if odd > len(text[:20_000]) * 0.02:
        raise DocumentError("This file holds no readable text.")
    return text


def split(text: str) -> List[str]:
    """Cut at paragraphs, then lines, then sentences, so passages read well."""
    pieces = _pieces(text, ["\n\n", "\n", ". ", " "])
    passages: List[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) > _SIZE:
            passages.append(current.strip())
            tail = current[-_OVERLAP:]
            current = tail[tail.find(" ") + 1:] if " " in tail else ""
        current += piece
    if current.strip():
        passages.append(current.strip())
    return [passage for passage in passages if len(passage) > 15] or [text.strip()]


def _pieces(text: str, separators: List[str]) -> List[str]:
    if len(text) <= _SIZE:
        return [text]
    if not separators:  # one endless line, such as packed data
        return [text[at:at + _SIZE] for at in range(0, len(text), _SIZE)]
    mark, rest = separators[0], separators[1:]
    out: List[str] = []
    parts = text.split(mark)
    for index, part in enumerate(parts):
        part = part + mark if index < len(parts) - 1 else part
        out.extend(_pieces(part, rest))
    return out
