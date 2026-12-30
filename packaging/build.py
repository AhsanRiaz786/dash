"""Build Dash and its installer for the system this runs on.

    pip install -r requirements-dev.txt
    python packaging/build.py              the app and the installer
    python packaging/build.py --app-only   just the app, in dist/
    python packaging/build.py --check      open the app in dist/ and see that all of it works

Windows needs Inno Setup 7 (https://jrsoftware.org/isinfo.php), either installed or
unpacked in packaging/tools/inno. The results land in packaging/output.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT, BUILD, DIST = ROOT / "packaging/output", ROOT / "build", ROOT / "dist"
MADE_FROM = DIST / "made-from.txt"
sys.path.insert(0, str(ROOT))

from dash_app import __version__ as VERSION

VERSION_INFO = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=({parts}), prodvers=({parts}), mask=0x3f, flags=0, OS=0x40004,
                    fileType=1, subtype=0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
          StringStruct('CompanyName', 'Muhammad Faizan Anwar'),
          StringStruct('FileDescription', 'Dash'), StringStruct('FileVersion', '{version}'),
          StringStruct('InternalName', 'Dash'), StringStruct('OriginalFilename', 'Dash.exe'),
          StringStruct('LegalCopyright', '(c) 2026 Muhammad Faizan Anwar. All rights reserved.'), StringStruct('ProductName', 'Dash'),
          StringStruct('ProductVersion', '{version}')])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])])
"""


def run(*command: object) -> None:
    subprocess.run([str(part) for part in command], check=True, cwd=ROOT)


def source() -> str:
    """One number for the code and the build instructions. It changes with every edit."""
    total = hashlib.sha256()
    parts = [path for path in (ROOT / "dash_app").rglob("*") if path.is_file() and path.suffix != ".pyc"]
    for path in sorted([*parts, ROOT / "packaging/dash.spec", ROOT / "requirements.txt"]):
        total.update(f"{path.relative_to(ROOT).as_posix()}\0{path.stat().st_size}\0".encode())
        total.update(path.read_bytes())
    return total.hexdigest()


def same() -> None:
    """Stops when dist/ holds an app of other code, so an old one is never packed or passed as good."""
    if not MADE_FROM.exists() or MADE_FROM.read_text(encoding="utf-8").strip() != source():
        sys.exit("The app in dist/ was built from other code. Run python packaging/build.py first.")


def app() -> None:
    MADE_FROM.unlink(missing_ok=True)
    BUILD.mkdir(exist_ok=True)
    run(sys.executable, "packaging/make_icons.py")
    run(sys.executable, "packaging/notices.py")
    parts = ", ".join([*VERSION.split("."), "0"][:4])
    (BUILD / "version.txt").write_text(VERSION_INFO.format(parts=parts, version=VERSION),
                                       encoding="utf-8")
    code = source()
    run(sys.executable, "-m", "PyInstaller", "packaging/dash.spec", "--noconfirm",
        "--distpath", DIST, "--workpath", BUILD, "--log-level", "WARN")
    MADE_FROM.write_text(code + "\n", encoding="utf-8", newline="\n")


def windows() -> Path:
    places = [ROOT / "packaging/tools/inno/ISCC.exe",
              *(Path(os.environ[name]) / "Inno Setup 7/ISCC.exe"
                for name in ("ProgramFiles", "ProgramFiles(x86)") if name in os.environ)]
    compiler = next((place for place in places if place.exists()), shutil.which("ISCC"))
    if not compiler:
        sys.exit("Inno Setup is missing. The app itself is in dist/Dash.")
    run(compiler, "/Qp", f"/DVersion={VERSION}", "packaging/windows/dash.iss")
    return OUT / f"Dash-{VERSION}-windows-x64-setup.exe"


def macos() -> Path:
    """Signs with DASH_SIGN_IDENTITY when it is set; otherwise for this Mac only."""
    bundle, stage = DIST / "Dash.app", BUILD / "dmg"
    identity = os.environ.get("DASH_SIGN_IDENTITY", "-")
    real = [] if identity == "-" else ["--timestamp", "--options", "runtime"]
    # Parts of Qt that Dash does not use were left out. Links to them would lead nowhere, and macOS refuses those.
    for link in [one for one in bundle.rglob("*") if one.is_symlink() and not one.exists()]:
        print(f"No longer needed: {link.relative_to(bundle)}")
        link.unlink()
    run("codesign", "--force", "--deep", "--sign", identity, *real,
        "--entitlements", "packaging/macos/entitlements.plist", bundle)
    run("codesign", "--verify", "--deep", "--strict", bundle)
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    shutil.copytree(bundle, stage / "Dash.app", symlinks=True)
    (stage / "Applications").symlink_to("/Applications")
    chip = "apple-silicon" if os.uname().machine == "arm64" else "intel"
    target = OUT / f"Dash-{VERSION}-macos-{chip}.dmg"
    run("hdiutil", "create", "-volname", "Dash", "-srcfolder", stage, "-ov", "-format", "UDZO", target)
    return target


def check() -> int:
    program = DIST / ("Dash.app/Contents/MacOS/Dash" if sys.platform == "darwin" else "Dash/Dash.exe")
    report = BUILD / "check.json"
    report.unlink(missing_ok=True)
    # In a folder of its own, so the check leaves nothing in the data folder of whoever builds.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        code = subprocess.run([str(program), "--self-test", str(report)], timeout=180,
                              env={**os.environ, "DASH_HOME": home, "QML_DISABLE_DISK_CACHE": "1",
                                   "QSG_RHI_DISABLE_DISK_CACHE": "1"}).returncode
    print(report.read_text(encoding="utf-8") if report.exists() else "Dash wrote no report")
    return code


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--app-only", action="store_true")
    parser.add_argument("--installer-only", action="store_true", help="use the app already in dist/")
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    if arguments.check or arguments.installer_only:
        same()
    if arguments.check:
        sys.exit(check())
    if not arguments.installer_only:
        app()
    if arguments.app_only:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    target = macos() if sys.platform == "darwin" else windows()
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    Path(f"{target}.sha256").write_text(f"{digest}  {target.name}\n", encoding="utf-8", newline="\n")
    if sys.platform == "win32":  # what the download page of the website shows
        facts = {"file": target.name, "version": VERSION, "bytes": target.stat().st_size, "sha256": digest}
        (ROOT / "website/lib/installer.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{target}\n{target.stat().st_size / 1e6:.0f} MB, sha256 {digest}")


if __name__ == "__main__":
    main()
