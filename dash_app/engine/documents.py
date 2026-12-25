"""Read the files people add and cut them into passages."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import List
from xml.etree import ElementTree

from dash_app.engine.errors import AnswerError

TEXT_TYPES = (".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".h",
              ".cpp", ".cs", ".go", ".rs", ".rb", ".php", ".sql", ".html", ".css", ".json", ".csv")
TYPES = (".pdf", ".docx") + TEXT_TYPES
MAX_BYTES = 25 * 1024 * 1024
_SIZE = 700      # characters per passage
_OVERLAP = 90
_WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class DocumentError(AnswerError):
    def __init__(self, message: str) -> None:
        super().__init__("document", message)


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


def read_text(path: Path) -> str:
    """All the text in a file, or a DocumentError that says what to do."""
    check(path)
    kind = path.suffix.lower()
    try:
        if kind == ".pdf":
            text = _read_pdf(path)
        elif kind == ".docx":
            text = _read_docx(path)
        else:
            text = _read_plain(path)
    except DocumentError:
        raise
    except PermissionError as error:
        raise DocumentError("Another program is using this file. Close it there first.") from error
    except Exception as error:  # damaged files fail in many different ways
        raise DocumentError("Dash could not open this file. It may be damaged.") from error
    text = re.sub(r"[ \t]+", " ", text).replace("\x00", "")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 20:
        raise DocumentError("No text found. If this is a scan, export it with text first.")
    return text


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    if reader.is_encrypted and not reader.decrypt(""):
        raise DocumentError("This PDF has a password. Save a copy without one.")
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def _read_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        info = archive.getinfo("word/document.xml")
        if info.file_size > MAX_BYTES * 4:
            raise DocumentError("This Word file is too large to read.")
        root = ElementTree.fromstring(archive.read(info))
    lines = ("".join(node.text or "" for node in paragraph.iter(f"{_WORD_NS}t"))
             for paragraph in root.iter(f"{_WORD_NS}p"))
    return "\n".join(lines)


def _read_plain(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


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
