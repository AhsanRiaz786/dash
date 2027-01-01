"""Tell every copy of Dash about a new version.

    python packaging/update_notice.py key
    python packaging/update_notice.py write --text "Your notes open faster." packaging/output/*

`key` makes the signing key once and prints its public half, which belongs in dash_app/core/updates.py.
The private half stays in one file outside the code (DASH_UPDATE_KEY, or .dash-signing/update.key in your
home folder). Keep a copy somewhere safe: without it nobody can send an update to the copies that are out.

`write` signs packaging/output/update.json. Dash looks at that file on its website, so putting it there sends it out.
    --kind soft    a small card says that the new version is ready (the usual way)
    --kind quiet   no card; it installs when Dash is closed
    --oldest 1.1.0 older versions have to update before they go on. Only for something dangerous or broken.
"""

import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from nacl.signing import SigningKey

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dash_app import __version__
from dash_app.core import updates

KEY = Path(os.environ.get("DASH_UPDATE_KEY") or Path.home() / ".dash-signing/update.key")
PLACE = "https://github.com/m-faizananwar/dash/releases/download"
SYSTEMS = {"-windows-x64-setup.exe": "windows", "-macos-apple-silicon.dmg": "mac-apple-silicon",
           "-macos-intel.dmg": "mac-intel", "-linux-x86_64.AppImage": "linux-x86_64",
           "-linux-aarch64.AppImage": "linux-arm64"}


def make_key() -> None:
    if KEY.exists():
        print("There is a key already. It was left as it is.")
    else:
        KEY.parent.mkdir(parents=True, exist_ok=True)
        KEY.touch(mode=0o600)
        if sys.platform == "win32":  # only the person who made it may read it
            subprocess.run(["icacls", str(KEY), "/inheritance:r", "/grant:r", f"{os.environ['USERNAME']}:F"],
                           check=True, capture_output=True)
        KEY.write_text(base64.b64encode(bytes(SigningKey.generate())).decode(), encoding="ascii")
    print("Public half:", base64.b64encode(bytes(_key().verify_key)).decode())


def _key() -> SigningKey:
    return SigningKey(base64.b64decode(KEY.read_text(encoding="ascii")))


def write(options: argparse.Namespace) -> None:
    version, files = options.version, {}
    for path in map(Path, options.files):
        system = next((name for end, name in SYSTEMS.items() if path.name.endswith(end)), None)
        if not system:
            continue
        if path.name.split("-")[1] != version:
            sys.exit(f"{path.name} is not version {version}")
        files[system] = {"url": f"{options.place}/{options.tag or "v" + version}/{path.name}", "bytes": path.stat().st_size,
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    if set(files) != set(SYSTEMS.values()) and not options.some:
        sys.exit(f"Missing: {', '.join(sorted(set(SYSTEMS.values()) - set(files)))}. Use --some to leave them out.")
    body = json.dumps({"version": version, "oldest": options.oldest, "kind": options.kind, "title": options.title,
                       "text": options.text, "files": files}, ensure_ascii=False).encode()
    signed = {"body": base64.b64encode(body).decode(),
              "signature": base64.b64encode(_key().sign(body).signature).decode()}
    text = json.dumps(signed, indent=2) + "\n"
    updates.read(text.encode())  # the app has to accept it
    Path(options.out).write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(json.loads(body), indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parts = parser.add_subparsers(dest="what", required=True)
    parts.add_parser("key")
    one = parts.add_parser("write")
    one.add_argument("files", nargs="+")
    one.add_argument("--version", default=__version__)
    one.add_argument("--oldest", default="0.0.0")
    one.add_argument("--kind", choices=("soft", "quiet"), default="soft")
    one.add_argument("--title", default="")
    one.add_argument("--text", default="")
    one.add_argument("--some", action="store_true", help="not every system has this version")
    one.add_argument("--place", default=PLACE)
    one.add_argument("--tag", default="", help="the name of the release on GitHub, when it is not v and the version")
    one.add_argument("--out", default=str(ROOT / "packaging/output/update.json"))
    options = parser.parse_args()
    make_key() if options.what == "key" else write(options)


if __name__ == "__main__":
    main()
