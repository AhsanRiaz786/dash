"""Server addresses: whose machine is it, and what did somebody leave out."""

from __future__ import annotations

import ipaddress
import re
import socket
from typing import Optional, Union
from urllib.parse import urlsplit

_SHARED = ipaddress.ip_network("100.64.0.0/10")  # private networks over the internet use these
_AT_HOME = (".local", ".lan", ".home", ".home.arpa", ".internal", ".intranet", ".localdomain",
            ".localhost", ".private", ".corp", ".fritz.box", ".ts.net")


# With one of these, two programs can read two different servers out of one address.
_TWOFOLD = re.compile(r"[\\@\s\x00-\x20\x7f]")
_HOST = re.compile(r"[\w.-]+|[0-9a-f:.]+(%[\w.-]+)?")


def _parts(address: str) -> tuple:
    """The scheme and the server, or nothing when there is any doubt about them."""
    address = address.strip()
    try:
        parts = urlsplit(address if "://" in address else f"//{address.lstrip('/')}")
        host = (parts.hostname or "").rstrip(".").lower()
        return (parts.scheme, host) if _HOST.fullmatch(host) and not _TWOFOLD.search(address) else ("", "")
    except ValueError:
        return "", ""


def sound(address: str) -> bool:
    """It names one server, and every program reads the same one out of it."""
    return _parts(address)[0] in ("http", "https")


def sound_ws(address: str) -> bool:
    """It names one server over HTTP or WebSocket, with no ambiguity."""
    return _parts(address)[0] in ("http", "https", "ws", "wss")


def to_ws(address: str) -> str:
    """Turn an http or https base address into ws or wss, leaving WebSocket addresses alone."""
    address = address.strip()
    if not sound_ws(address):
        return ""
    scheme = _parts(address)[0]
    if scheme in ("ws", "wss"):
        return address
    target = "ws" if scheme == "http" else "wss"
    return target + address[len(scheme):]


def _number(host: str) -> Optional[Union[ipaddress.IPv4Address, ipaddress.IPv6Address]]:
    """A numbered address, also in the short forms that still reach a server: 127.1 or 2130706433."""
    try:
        found = ipaddress.ip_address(host)
        return getattr(found, "ipv4_mapped", None) or found
    except ValueError:
        try:
            return ipaddress.ip_address(socket.inet_aton(host))
        except (OSError, ValueError):
            return None


def server(path: str) -> str:
    """The other computer that a path leads to, as in //server/share. Empty for a file on this one."""
    return re.split(r"[\\/]", path[2:] + "/")[0] or "?" if re.match(r"[\\/]{2}", path) else ""


def here(address: str) -> bool:
    """This very computer."""
    host = _parts(address)[1]
    number = _number(host)
    return number.is_loopback if number else host == "localhost" or host.endswith(".localhost")


def host(address: str) -> str:
    return _parts(address)[1]


def nearby(address: str) -> bool:
    """Perhaps a machine of the person's own, so no company gets a question in its place.

    Companies always answer over https, so anything without it counts as well."""
    return _parts(address)[0] in ("http", "ws") or at_home(address)


def at_home(address: str) -> bool:
    """Surely a machine of the person's own, here or on their network."""
    host = _parts(address)[1]
    if not host.isascii():  # such letters can turn into a dot on their way
        return False
    number = _number(host)
    if number:
        return number.is_private or number.version == 4 and number in _SHARED
    return host == "fritz.box" or host.endswith(_AT_HOME) or bool(host) and "." not in host


def site(address: str) -> str:
    """The server behind an address, without the path. Two addresses of one server give the same."""
    scheme, host = _parts(address)
    try:
        port = urlsplit(address).port
    except ValueError:
        port = None
    return f"{scheme}://{host}:{port or (80 if scheme in ('http', 'ws') else 443)}" if host else ""


def complete(address: str) -> str:
    """Add the beginning that people leave out."""
    address = address.strip()
    if not address or "://" in address:
        return address
    return f"{'http' if nearby(address) else 'https'}://{address.lstrip('/')}"
