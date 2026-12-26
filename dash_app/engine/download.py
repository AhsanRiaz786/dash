"""Download model files with progress, resume and a checksum."""

from __future__ import annotations

import contextlib
import hashlib
import os
import threading
from pathlib import Path
from typing import Callable, Iterable

import requests

from dash_app.core import log
from dash_app.engine.catalog import Model, ModelFile
from dash_app.engine.errors import AnswerError

_log = log.get("download")
_CHUNK = 1 << 18
_QUIET, _TRIES = 5, 6  # seconds without a byte, and how often to ask again before giving up
Progress = Callable[[int, int], None]


class DownloadError(AnswerError):
    def __init__(self, message: str, fix: str) -> None:
        super().__init__("no_models", message, fix)


def _dropped() -> DownloadError:
    return DownloadError("The connection dropped.",
                         "What arrived is kept, so the download carries on from there.")


class Cancelled(Exception):
    pass


def _host() -> str:
    return os.environ.get("DASH_MODEL_HOST", "https://huggingface.co").rstrip("/")


def _digest(path: Path) -> "hashlib._Hash":
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(_CHUNK * 4):
            digest.update(block)
    return digest


def _pull(url: str, partial: Path, have: int, cancel: threading.Event,
          on_bytes: Callable[[int], None]) -> None:
    """One request for the bytes that are still missing."""
    headers = {"Range": f"bytes={have}-"} if have else {}
    with requests.get(url, headers=headers, stream=True, timeout=(10, _QUIET), auth=lambda plain: plain) as reply:
        reply.raise_for_status()
        if have and reply.status_code != 206:  # the server ignored the resume request
            on_bytes(-have)
            have = 0
        with open(partial, "ab" if have else "wb") as out:
            for block in reply.iter_content(_CHUNK):
                if cancel.is_set():
                    raise Cancelled
                out.write(block)
                on_bytes(len(block))


def _fetch(model: Model, item: ModelFile, cancel: threading.Event,
           on_bytes: Callable[[int], None]) -> None:
    target = model.folder / Path(item.path).name
    if target.is_file() and target.stat().st_size == item.size:
        on_bytes(item.size)
        return
    partial = target.with_name(target.name + ".part")
    have = partial.stat().st_size if partial.exists() else 0
    if have > item.size:
        partial.unlink()
        have = 0
    on_bytes(have)
    url = f"{_host()}/{model.repo}/resolve/{model.revision}/{item.path}"
    tries = 0
    while have < item.size:
        if cancel.is_set():
            raise Cancelled
        try:
            _pull(url, partial, have, cancel, on_bytes)
            break
        except requests.RequestException as error:
            now = partial.stat().st_size if partial.exists() else 0
            tries = 1 if now > have else tries + 1
            stalled = "timed out" in str(error).lower() and not isinstance(error, requests.ConnectTimeout)
            if not stalled or tries >= _TRIES:
                raise
            have = now
    if partial.stat().st_size < item.size:
        raise _dropped()
    if partial.stat().st_size > item.size or (
            _digest(partial).hexdigest() != item.sha256):
        partial.unlink()
        raise DownloadError("A file arrived damaged.", "Start the download again.")
    os.replace(partial, target)


def trusted(model: Model) -> bool:
    """Compared with the published checksums once more, before anything reads the files.

    A file of the right size is not enough: another program could have put one there. A file that is not
    on the list goes as well, because it could change how the others are read."""
    known = {Path(item.path).name for item in model.files}
    for file in model.folder.glob("*"):
        if file.is_file() and file.name.removesuffix(".part") not in known:
            _log.warning("Removed %s, which does not belong to %s", file.name, model.id)
            file.unlink()
    return drop_broken([model]) == 0 and model.ready


def drop_broken(models: Iterable[Model]) -> int:
    """Remove files that are not what they should be, so they are downloaded again."""
    files = [(item, model.folder / Path(item.path).name) for model in models for item in model.files]
    files = [(item, file) for item, file in files if file.is_file()]
    broken = [file for item, file in files if file.stat().st_size != item.size
              or _digest(file).hexdigest() != item.sha256]
    for file in broken:
        file.unlink(missing_ok=True)
    return len(broken)


def drop_parts(models: Iterable[Model]) -> None:
    """Throw away what a cancelled download left. Finished files stay."""
    for model in models:
        for file in model.folder.glob("*.part"):
            with contextlib.suppress(OSError):
                file.unlink()


def damaged() -> AnswerError:
    return AnswerError("no_models", "A speech file on this computer was damaged.",
                       "Dash removed it. Download it again, once, in Settings, Listening.")


def download(models: Iterable[Model], on_progress: Progress, cancel: threading.Event) -> None:
    """Fetch every missing file. `on_progress(done, total)` counts bytes."""
    models = list(models)
    total = sum(model.size for model in models)
    done = 0

    def count(amount: int) -> None:
        nonlocal done
        done += amount
        on_progress(done, total)

    try:
        for model in models:
            model.folder.mkdir(parents=True, exist_ok=True)
            for item in model.files:
                _fetch(model, item, cancel, count)
    except requests.HTTPError as error:
        code = error.response.status_code if error.response is not None else "?"
        raise DownloadError(f"The download server answered with an error ({code}).",
                            "Try again in a few minutes.") from error
    except requests.RequestException as error:  # also a file system error, so it comes first
        _log.warning("Download interrupted: %s", type(error).__name__)
        raise _dropped() from error
    except OSError as error:
        raise DownloadError("Dash could not save the files.",
                            "Check that this disk has space left.") from error
