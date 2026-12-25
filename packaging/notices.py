"""Collect the licences of everything that ships inside the app into build/LICENCES.txt."""

import importlib.metadata as metadata
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "dash_app" / "assets"
SKIP = {"av", "pip", "setuptools"}  # not in the app

INTRO = """Dash is open source under the MIT licence:
https://github.com/m-faizananwar/dash

It includes the work of others, listed below with their licences.

Qt and PySide6 are used under the GNU Lesser General Public License, version 3.
They are separate library files next to the app, so you can replace them with your
own build. Their source code is at https://download.qt.io/official_releases/ and
https://code.qt.io/cgit/pyside/pyside-setup.git

The speech and search models are downloaded on first use and are not in the
installer: Whisper (MIT, OpenAI), all-MiniLM-L6-v2 (Apache 2.0, sentence-transformers).
"""


def wanted() -> list:
    """The packages in requirements.txt and everything they need here."""
    names = [re.split(r"[<>=;\s]", line)[0] for line in
             (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
             if line and not line.startswith("#")]
    found, queue = {}, names
    while queue:
        name = re.sub(r"[-_.]+", "-", queue.pop()).lower()
        if name in found or name in SKIP:
            continue
        try:
            package = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue  # for the other system
        found[name] = package
        for need in package.requires or []:
            if "extra ==" not in need:
                queue.append(re.split(r"[<>=!~;\[\s(]", need)[0])
    return [found[name] for name in sorted(found)]


def text_of(package) -> str:
    parts = []
    for file in package.files or []:
        if re.match(r"(licen[cs]e|copying|notice)", file.name, re.IGNORECASE) \
                and ".dist-info" in str(file):
            path = Path(str(package.locate_file(file)))
            if path.is_file():
                parts.append(path.read_text(encoding="utf-8", errors="replace").strip())
    return "\n\n".join(dict.fromkeys(parts))


def main() -> None:
    line = "=" * 78
    sections = [INTRO, f"{line}\nPython {sys.version.split()[0]} (PSF licence)\n"
                       "https://docs.python.org/3/license.html"]
    for package in wanted():
        info = package.metadata
        kind = info.get("License-Expression") or (info.get("License") or "").split("\n")[0]
        kind = kind or next((c.split("::")[-1].strip() for c in info.get_all("Classifier") or []
                             if c.startswith("License")), "see below")
        sections.append(f"{line}\n{info['Name']} {package.version} ({kind[:80]})\n\n"
                        f"{text_of(package)}")
    for file in sorted([*(ROOT / "packaging/licences").glob("*.txt"), *ASSETS.glob("fonts/*.txt"), *ASSETS.glob("*LICENSE.txt")]):
        sections.append(f"{line}\n{file.stem}\n\n{file.read_text(encoding='utf-8').strip()}")
    target = ROOT / "build" / "LICENCES.txt"
    target.parent.mkdir(exist_ok=True)
    target.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    print(f"{len(sections) - 1} licences in {target}")


if __name__ == "__main__":
    main()
