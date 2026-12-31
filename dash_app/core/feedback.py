"""The address of the feedback page. Dash sends nothing by itself: the page opens in the browser."""

from __future__ import annotations

import os
import re
import sys
from urllib.parse import quote

import dash_app

PAGE = "https://lab.m-faizananwar.com/feedback"
KINDS = ("problem", "idea", "review")
SYSTEMS = {"win32": "Windows", "darwin": "Mac"}


def address(kind: str, screen: str) -> str:
    """Only the version, Mac or Windows, and the name of the screen go along. Never words, names or errors."""
    base = os.environ.get("DASH_FEEDBACK_PAGE", "").strip() or PAGE
    parts = {"product": "dash", "kind": kind if kind in KINDS else "problem",
             "version": f"{dash_app.__version__[:12]} {SYSTEMS.get(sys.platform, 'Linux')}",
             "page": re.sub(r"[^A-Za-z0-9 .,_/+-]", "", screen)[:40], "lang": "en"}
    return base + "?" + "&".join(f"{name}={quote(value, safe='/')}" for name, value in parts.items())
