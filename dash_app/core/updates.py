"""Is there a newer Dash, and is it really ours?

The website holds one small signed file. Dash reads it when it opens and once a day, and sends nothing
along. The signature is checked against the key below, so neither the website nor the place the installers
are kept in can hand Dash anything that its maker did not sign. Signed with packaging/update_notice.py.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import platform
import re
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Tuple

import requests

import dash_app
from dash_app.core import log, paths

_log = log.get("updates")
KEY = "l5q+Qqbrj9WqWDeZ5kFnO7pr6vQNhqlwqszrv/d9bn4="
PAGE = "https://dash.m-faizananwar.com/download/"
_LARGEST = 600_000_000


class Wrong(ValueError):
    """What arrived is not what the maker of Dash signed."""


@dataclass(frozen=True)
class Notice:
    version: str
    must: bool      # this copy is too old to go on
    quiet: bool     # nobody needs to be told
    title: str
    text: str
    url: str        # empty when there is no file for this computer
    size: int
    sha256: str


def host() -> str:
    """Empty when Dash runs from its source code: whoever has that gets new versions another way."""
    given = os.environ.get("DASH_UPDATE_HOST", "").strip().rstrip("/")
    return given or ("https://dash.m-faizananwar.com" if getattr(sys, "frozen", False) else "")


def number(version: str) -> Tuple[int, ...]:
    if not isinstance(version, str) or not re.fullmatch(r"\d{1,5}(\.\d{1,5}){1,3}", version):
        raise Wrong("not a version")
    return tuple(int(part) for part in (version.split(".") + ["0"] * 3)[:4])


def system() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        # Copies up to 1.3.0 ask for "macos-..." and only close when they should swap themselves. They find
        # nothing under these names, so their button opens the download instead.
        return "mac-apple-silicon" if platform.machine() == "arm64" else "mac-intel"
    if sys.platform.startswith("linux"):
        return "linux-arm64" if platform.machine().lower() in ("aarch64", "arm64") else "linux-x86_64"
    return ""


def read(raw: bytes) -> dict:
    """The signed words, or Wrong."""
    from nacl.exceptions import CryptoError
    from nacl.signing import VerifyKey

    try:
        outer = json.loads(raw)
        body = base64.b64decode(outer["body"], validate=True)
        VerifyKey(base64.b64decode(KEY)).verify(body, base64.b64decode(outer["signature"], validate=True))
        return json.loads(body)
    except (CryptoError, ValueError, TypeError, KeyError) as error:
        raise Wrong(type(error).__name__) from error


def understand(told: dict) -> Optional[Notice]:
    """What the signed words mean for this copy. None when it is new enough."""
    version, mine = told["version"], number(dash_app.__version__)
    if number(version) <= mine:
        return None
    file = told.get("files", {}).get(system()) or {}
    if file and not (re.fullmatch(r"[0-9a-f]{64}", file["sha256"]) and 0 < file["bytes"] < _LARGEST):
        raise Wrong("not a file")
    words = lambda name, most: str(told.get(name) or "").strip()[:most]
    return Notice(version, number(told.get("oldest") or "0.0") > mine, told.get("kind") == "quiet",
                  words("title", 60) or f"Dash {version} is ready", words("text", 180),
                  file.get("url", ""), file.get("bytes", 0), file.get("sha256", ""))


def look() -> Optional[Notice]:
    with requests.get(f"{host()}/update.json", timeout=(8, 8), stream=True, auth=lambda plain: plain,
                      headers={"User-Agent": "Dash", "Cache-Control": "no-cache"}) as reply:
        reply.raise_for_status()
        return understand(read(reply.raw.read(20_000, decode_content=True)))


# -- the file ----------------------------------------------------------------


def folder() -> Path:
    place = paths.sub_dir("cache") / "updates"
    place.mkdir(exist_ok=True)
    return place


def whole(file: Path, notice: Notice) -> bool:
    if not file.is_file() or file.stat().st_size != notice.size:
        return False
    digest = hashlib.sha256()
    with open(file, "rb") as handle:
        while block := handle.read(1 << 20):
            digest.update(block)
    return digest.hexdigest() == notice.sha256


def fetch(notice: Notice, cancel: threading.Event, on_part: Callable[[float], None]) -> Path:
    """Downloads the installer, carrying on where an earlier try stopped."""
    target = folder() / f"Dash-{notice.version}{Path(notice.url).suffix}"
    if whole(target, notice):
        return target
    tidy(keep=notice.version)
    part = target.with_name(target.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    if have >= notice.size:
        part.unlink()
        have = 0
    headers = {"User-Agent": "Dash", **({"Range": f"bytes={have}-"} if have else {})}
    with requests.get(notice.url, headers=headers, stream=True, timeout=(10, 20), auth=lambda plain: plain) as reply:
        reply.raise_for_status()
        if reply.status_code != 206:
            have = 0
        with open(part, "ab" if have else "wb") as out:
            for block in reply.iter_content(1 << 18):
                if cancel.is_set():
                    raise InterruptedError
                have += len(block)
                if have > notice.size:
                    break
                out.write(block)
                on_part(have / notice.size)
    if have < notice.size:
        raise OSError("The connection dropped")
    if not whole(part, notice):
        part.unlink()
        raise Wrong("another file")
    os.replace(part, target)
    return target


def tidy(keep: str = "") -> None:
    """Installers that are of no use any more."""
    for file in folder().iterdir():
        if file.is_file() and file.name != "tried.json" and not (keep and file.name.startswith(f"Dash-{keep}.")):
            with contextlib.suppress(OSError):
                file.unlink()


def tries(version: str) -> int:
    """How often this version was installed without arriving. Twice is enough, and so is one clear no from the Mac."""
    try:
        told = json.loads((folder() / "tried.json").read_text(encoding="utf-8"))
        if told["version"] != version:
            return 0
        return max(int(told["times"]), 2 if (folder() / "stuck").exists() else 0)
    except (OSError, ValueError, TypeError, KeyError):
        return 0


def tried(version: str) -> None:
    times = tries(version) + 1
    with contextlib.suppress(OSError):
        (folder() / "stuck").unlink(missing_ok=True)
        (folder() / "tried.json").write_text(json.dumps({"version": version, "times": times}), encoding="utf-8")
