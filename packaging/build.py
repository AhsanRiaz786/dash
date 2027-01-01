"""Build Dash and its installer for the system this runs on.

    pip install -r requirements-dev.txt
    python packaging/build.py              the app and the installer
    python packaging/build.py --app-only   just the app, in dist/
    python packaging/build.py --check      open the app in dist/ and see that all of it works

Windows needs Inno Setup 7 (https://jrsoftware.org/isinfo.php), either installed or
unpacked in packaging/tools/inno. Linux needs dpkg-deb and pinned appimagetool plus
type2-runtime in packaging/tools/. The results land in packaging/output.
"""

import argparse
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
OUT, BUILD, DIST = ROOT / "packaging/output", ROOT / "build", ROOT / "dist"
MADE_FROM = DIST / "made-from.txt"
APP_ID = "io.github.m-faizananwar.dash"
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

LINUX_DEPENDS = ", ".join([
    "libxcb-cursor0", "libxcb-icccm4", "libxcb-image0", "libxcb-keysyms1",
    "libxcb-randr0", "libxcb-render-util0", "libxcb-render0", "libxcb-shape0",
    "libxcb-shm0", "libxcb-sync1", "libxcb-util1", "libxcb-xfixes0", "libxcb-xkb1",
    "libxcb-glx0", "libx11-xcb1", "libx11-6", "libxtst6", "libxkbcommon0",
    "libxkbcommon-x11-0", "libportaudio2", "libpulse0", "libdbus-1-3", "libegl1",
    "libgl1", "libfontconfig1", "libfreetype6", "libgssapi-krb5-2", "libbrotli1",
    "libzstd1", "libglib2.0-0t64 | libglib2.0-0", "libsecret-1-0",
    "libwayland-client0", "libwayland-cursor0", "libwayland-egl1",
])

LINUX_POST_SCRIPT = """#!/bin/sh
set -e
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
"""


def run(*command: object, env: dict = None) -> None:
    subprocess.run([str(part) for part in command], check=True, cwd=ROOT, env=env)


def source() -> str:
    """One number for the code and the build instructions. It changes with every edit."""
    total = hashlib.sha256()
    parts = [path for path in (ROOT / "dash_app").rglob("*") if path.is_file() and path.suffix != ".pyc"]
    if (ROOT / "packaging/linux").exists():
        parts.extend(path for path in (ROOT / "packaging/linux").rglob("*") if path.is_file())
    for path in sorted([*parts, ROOT / "packaging/dash.spec", ROOT / "requirements.txt", ROOT / "NOTICES.txt"]):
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
    if sys.platform == "win32":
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
    _strip_dangling(bundle)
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


def _strip_dangling(folder: Path) -> None:
    for link in [one for one in folder.rglob("*") if one.is_symlink() and not one.exists()]:
        print(f"No longer needed: {link.relative_to(folder)}")
        link.unlink()


def _parse_ver(text: str) -> tuple:
    return tuple(int(part) for part in text.split("."))


def _check_glibc(folder: Path, limit: str) -> None:
    cap = _parse_ver(limit)
    targets = [folder / "Dash", *(p for p in folder.rglob("*.so*") if p.is_file() and not p.is_symlink())]
    offenders = []
    for path in targets:
        if not path.is_file():
            continue
        out = subprocess.run(["readelf", "-V", str(path)], capture_output=True, text=True).stdout
        versions = {_parse_ver(m) for m in re.findall(r"GLIBC_(\d+\.\d+(?:\.\d+)?)", out)}
        worst = max(versions) if versions else ()
        if worst and worst > cap:
            offenders.append(f"{path.relative_to(folder)}: GLIBC_{'.'.join(map(str, worst))}")
    if offenders:
        sys.exit(f"Binaries exceed DASH_MAX_GLIBC={limit}:\n" + "\n".join(offenders))


def _render_desktop(exec_cmd: str) -> str:
    template = (ROOT / "packaging/linux/io.github.m-faizananwar.dash.desktop").read_text(encoding="utf-8")
    return template.replace("@EXEC@", exec_cmd)


def _render_metainfo() -> str:
    template = (ROOT / "packaging/linux/io.github.m-faizananwar.dash.metainfo.xml").read_text(encoding="utf-8")
    today = datetime.date.today().isoformat()
    return template.replace("@VERSION@", VERSION).replace("@DATE@", today)


def _copy_hicolor(prefix: Path) -> None:
    src = BUILD / "icons"
    if not src.exists():
        return
    dst = prefix / "usr/share/icons/hicolor"
    for item in src.rglob("*.png"):
        target = dst / item.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)


def _find_library_file(name: str) -> str:
    out = subprocess.run(["ldconfig", "-p"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if name in line and "=>" in line:
            candidate = line.split("=>", 1)[1].strip()
            if Path(candidate).is_file():
                return candidate
    return ""


def _build_deb(dist_dir: Path, deb_arch: str) -> Path:
    stage = BUILD / "deb"
    shutil.rmtree(stage, ignore_errors=True)
    debian = stage / "DEBIAN"
    debian.mkdir(parents=True, mode=0o755)
    os.chmod(debian, 0o755)

    opt = stage / "opt/dash-desktop"
    opt.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dist_dir, opt, symlinks=True)
    # Use the distribution's libportaudio2 declared in Depends: instead of a bundled copy.
    for bundled_pa in (opt / "_internal/libportaudio.so.2", opt / "libportaudio.so.2"):
        if bundled_pa.exists():
            bundled_pa.unlink()

    bin_dir = stage / "usr/bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / "dash-desktop").symlink_to("/opt/dash-desktop/Dash")

    apps = stage / "usr/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    (apps / f"{APP_ID}.desktop").write_text(_render_desktop("/opt/dash-desktop/Dash"), encoding="utf-8")

    meta = stage / "usr/share/metainfo"
    meta.mkdir(parents=True, exist_ok=True)
    (meta / f"{APP_ID}.metainfo.xml").write_text(_render_metainfo(), encoding="utf-8")
    _copy_hicolor(stage)

    papers = stage / "usr/share/doc/dash-desktop"
    papers.mkdir(parents=True, exist_ok=True)
    (papers / "copyright").write_text((ROOT / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8")

    control = (
        "Package: dash-desktop\n"
        f"Version: {VERSION}\n"
        "Section: utils\n"
        "Priority: optional\n"
        f"Architecture: {deb_arch}\n"
        "Maintainer: Muhammad Faizan Anwar <https://github.com/m-faizananwar/dash>\n"
        f"Depends: {LINUX_DEPENDS}\n"
        "Recommends: gnome-keyring | kwalletmanager\n"
        "Description: Quiet notes from live sound and screen\n"
        " Dash listens to your computer, notices when someone asks a question,\n"
        " and shows an answer you can say using your own notes and resume.\n"
    )
    (debian / "control").write_text(control, encoding="utf-8")
    for script_name in ("postinst", "postrm"):
        script = debian / script_name
        script.write_text(LINUX_POST_SCRIPT, encoding="utf-8")
        os.chmod(script, 0o755)

    target = OUT / f"Dash-{VERSION}-linux-{deb_arch}.deb"
    run("dpkg-deb", "--root-owner-group", "--build", stage, target)
    return target


def _build_appimage(dist_dir: Path, appimage_arch: str) -> Path:
    tools = ROOT / "packaging/tools"
    tool_candidates = [tools / "appimagetool", tools / f"appimagetool-{appimage_arch}.AppImage"]
    appimagetool = next((p for p in tool_candidates if p.exists()), shutil.which("appimagetool"))
    runtime = tools / f"runtime-{appimage_arch}"
    if not appimagetool or not runtime.exists():
        sys.exit(
            f"AppImage tools are missing ({appimagetool or 'appimagetool'}, {runtime}). "
            "The app itself is in dist/Dash."
        )
    os.chmod(appimagetool, 0o755)

    stage = BUILD / "AppDir"
    shutil.rmtree(stage, ignore_errors=True)
    usr_bin = stage / "usr/bin"
    usr_bin.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dist_dir, usr_bin, symlinks=True)

    internal = usr_bin / "_internal"
    internal.mkdir(parents=True, exist_ok=True)
    pa_override = os.environ.get("DASH_PORTAUDIO_SO", "").strip()
    if pa_override and Path(pa_override).is_file():
        shutil.copy2(pa_override, internal / "libportaudio.so.2")
    if not (internal / "libportaudio.so.2").exists():
        print("Without DASH_PORTAUDIO_SO the microphone needs libportaudio2 on the computer that runs this AppImage")
    for libname in ("libxcb-cursor.so.0",):
        if not (internal / libname).exists():
            found = _find_library_file(libname)
            if found:
                shutil.copy2(found, internal / libname)

    apprun = stage / "AppRun"
    shutil.copy2(ROOT / "packaging/linux/AppRun", apprun)
    os.chmod(apprun, 0o755)

    desktop_text = _render_desktop("AppRun")
    (stage / f"{APP_ID}.desktop").write_text(desktop_text, encoding="utf-8")
    apps = stage / "usr/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    (apps / f"{APP_ID}.desktop").write_text(desktop_text, encoding="utf-8")

    meta = stage / "usr/share/metainfo"
    meta.mkdir(parents=True, exist_ok=True)
    (meta / f"{APP_ID}.metainfo.xml").write_text(_render_metainfo(), encoding="utf-8")

    _copy_hicolor(stage)
    icon_256 = BUILD / f"icons/256x256/apps/{APP_ID}.png"
    root_icon = stage / f"{APP_ID}.png"
    shutil.copy2(icon_256 if icon_256.exists() else BUILD / "dash.png", root_icon)
    (stage / ".DirIcon").symlink_to(root_icon.name)

    target = OUT / f"Dash-{VERSION}-linux-{appimage_arch}.AppImage"
    target.unlink(missing_ok=True)
    env = {**os.environ, "ARCH": appimage_arch}
    run(appimagetool, "--appimage-extract-and-run", "--runtime-file", runtime,
        "--no-appstream", stage, target, env=env)
    return target


def linux() -> List[Path]:
    dist_dir = DIST / "Dash"
    _strip_dangling(dist_dir)
    max_glibc = os.environ.get("DASH_MAX_GLIBC", "").strip()
    if max_glibc:
        _check_glibc(dist_dir, max_glibc)
    machine = os.uname().machine
    if machine in ("aarch64", "arm64"):
        appimage_arch, deb_arch = "aarch64", "arm64"
    else:
        appimage_arch, deb_arch = "x86_64", "amd64"
    return [_build_appimage(dist_dir, appimage_arch), _build_deb(dist_dir, deb_arch)]


def check() -> int:
    if sys.platform == "darwin":
        program = DIST / "Dash.app/Contents/MacOS/Dash"
    elif sys.platform == "win32":
        program = DIST / "Dash/Dash.exe"
    else:
        program = DIST / "Dash/Dash"
    report = BUILD / "check.json"
    report.unlink(missing_ok=True)
    env = {**os.environ, "QML_DISABLE_DISK_CACHE": "1", "QSG_RHI_DISABLE_DISK_CACHE": "1"}
    if sys.platform.startswith("linux") and not env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
        env.setdefault("QT_QPA_PLATFORM", "offscreen")
        env.setdefault("QT_QUICK_BACKEND", "software")
    # In a folder of its own, so the check leaves nothing in the data folder of whoever builds.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        code = subprocess.run([str(program), "--self-test", str(report)], timeout=180,
                              env={**env, "DASH_HOME": home}).returncode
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
    if sys.platform == "darwin":
        targets = [macos()]
    elif sys.platform == "win32":
        targets = [windows()]
    else:
        targets = linux()
    for target in targets:
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        Path(f"{target}.sha256").write_text(f"{digest}  {target.name}\n", encoding="utf-8", newline="\n")
        print(f"{target}\n{target.stat().st_size / 1e6:.0f} MB, sha256 {digest}")


if __name__ == "__main__":
    main()
