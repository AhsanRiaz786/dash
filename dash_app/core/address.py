"""Server addresses: whose machine is it, and what did somebody leave out."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

_SHARED = ipaddress.ip_network("100.64.0.0/10")  # private networks over the internet use these
_AT_HOME = (".local", ".lan", ".home", ".home.arpa", ".internal", ".intranet", ".localdomain",
            ".localhost", ".private", ".corp", "fritz.box", ".ts.net")


def _parts(address: str) -> tuple:
    try:
        parts = urlsplit(address if "://" in address else f"//{address.strip().lstrip('/')}")
        return parts.scheme, (parts.hostname or "").rstrip(".").lower()
    except ValueError:
        return "", ""


def here(address: str) -> bool:
    """This very computer."""
    host = _parts(address)[1]
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost" or host.endswith(".localhost")


def nearby(address: str) -> bool:
    """A machine of the person's own, here or on their network. In doubt it is one.

    Companies always answer over https, so anything without it counts as well."""
    scheme, host = _parts(address)
    if scheme == "http":
        return True
    try:
        number = ipaddress.ip_address(host)
        return number.is_private or number.version == 4 and number in _SHARED
    except ValueError:
        return host.endswith(_AT_HOME) or bool(host) and "." not in host


def site(address: str) -> str:
    """The server behind an address, without the path. Two addresses of one server give the same."""
    scheme, host = _parts(address)
    try:
        port = urlsplit(address).port
    except ValueError:
        port = None
    return f"{scheme}://{host}:{port or (80 if scheme == 'http' else 443)}" if host else ""


def complete(address: str) -> str:
    """Add the beginning that people leave out."""
    address = address.strip()
    if not address or "://" in address:
        return address
    return f"{'http' if nearby(address) else 'https'}://{address.lstrip('/')}"
