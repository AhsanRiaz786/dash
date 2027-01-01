# Builds the app folder (Windows/Linux) or Dash.app (macOS).
# Run packaging/build.py instead of calling this file yourself.

import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).parent
MAC = sys.platform == "darwin"
WIN = sys.platform == "win32"
LINUX = sys.platform.startswith("linux")
VERSION = re.search(r'"(.+)"', (ROOT / "dash_app/__init__.py").read_text().split("__version__")[1])[1]

datas = [(str(ROOT / "dash_app/assets"), "dash_app/assets"),
         (str(ROOT / "dash_app/ui/qml"), "dash_app/ui/qml"),
         (str(ROOT / "build/LICENCES.txt"), "."),
         *collect_data_files("faster_whisper")]
if MAC:
    hidden = ["keyring.backends.macOS", "websockets.sync.client"]
elif LINUX:
    hidden = ["keyring.backends.SecretService", "secretstorage", "jeepney",
              "jeepney.io.blocking", "cryptography", "websockets.sync.client"]
else:
    hidden = ["keyring.backends.Windows", "websockets.sync.client"]
# The media decoder and the tools for making models never run in the app.
excluded = ["av", "hf_xet", "tkinter", "PIL", "matplotlib", "torch", "pytest", "IPython", "pandas", "scipy",
            "onnxruntime.quantization", "onnxruntime.transformers", "onnxruntime.tools",
            "numpy.f2py", "numpy.testing", "unittest", "pydoc", "PySide6.QtDesigner"]

analysis = Analysis([str(ROOT / "dash_app/__main__.py")], pathex=[str(ROOT)], datas=datas,
                    hiddenimports=hidden, excludes=excluded, noarchive=False, optimize=1)

# Qt parts the interface does not use. Everything here was checked by running the app without it.
_UNUSED_COMMON = r"""(
    PySide6[/\\](Qt[/\\])?(translations|resources|metatypes|typesystems|glue|include|scripts)[/\\]
  | qml[/\\](QtTest|QtNetwork|QtQml[/\\]XmlListModel|QtQuick[/\\](Particles|Pdf|Scene2D|Scene3D
      |Timeline|VirtualKeyboard|LocalStorage|VectorImage|tooling|NativeStyle
      |Controls[/\\](Fusion|FluentWinUI3|Imagine|Material|Universal|Windows|macOS|iOS|designer)))
  | Qt6?(Pdf|Quick3D|VirtualKeyboard|Test|Designer|QuickTest|QuickParticles|QuickTimeline|Concurrent
      |QuickControls2(Fusion|FluentWinUI3|Imagine|Material|Universal|Windows)
      |QmlLocalStorage|QmlXmlListModel|QuickVectorImage|Sql)\w*\.
  | plugins[/\\](qmltooling|sqldrivers|designer|generic|networkinformation)
  | opengl32sw\.dll
)"""
_UNUSED_LINUX = r"""(
    plugins[/\\]platforminputcontexts[/\\]libqtvirtualkeyboardplugin\.so
  | plugins[/\\](wayland-graphics-integration-server|egldeviceintegrations)[/\\]
  | plugins[/\\]platforms[/\\]libq(eglfs|linuxfb|vkkhrdisplay|vnc|minimalegl)\.so
  | libQt6(WaylandCompositor|WaylandEglCompositorHwIntegration|EglFSDeviceIntegration|EglFsKms\w*)\.so
)"""
_UNUSED_NON_LINUX = r"plugins[/\\]platforminputcontexts[/\\]"
UNUSED = re.compile(_UNUSED_COMMON, re.VERBOSE)
UNUSED_PLATFORM = re.compile(_UNUSED_LINUX if LINUX else _UNUSED_NON_LINUX, re.VERBOSE)

# Host ABI libraries that must come from the user's Linux distribution (AppImage excludelist).
_LINUX_ABI_EXCLUDE = (
    "libstdc++.so", "libgcc_s.so",
    "libglib-2.0.so", "libgobject-2.0.so", "libgio-2.0.so", "libgmodule-2.0.so", "libgthread-2.0.so",
    "libgtk-3.so", "libgdk-3.so", "libpango", "libcairo", "libatk", "libgdk_pixbuf",
    "libepoxy.so", "libpixman-1.so", "libfribidi.so", "libthai.so",
    "libdbus-1.so", "libfontconfig.so", "libfreetype.so", "libharfbuzz.so",
    "libX11", "libXext.so", "libXrender.so", "libXi.so", "libXfixes.so", "libXtst.so",
    "libXrandr.so", "libXcursor.so", "libXdamage.so", "libXcomposite.so", "libXinerama.so",
    "libICE.so", "libSM.so", "libxcb.so.1",
    "libGL", "libEGL", "libdrm.so", "libgbm.so",
    "libwayland-client.so", "libwayland-cursor.so", "libwayland-egl.so", "libwayland-server.so",
    "libpulse", "libpipewire", "libasound.so", "libxkbcommon",
    "libsystemd.so", "libmount.so", "libblkid.so", "libselinux.so",
    "libpcre2", "libffi.so", "libexpat.so", "libz.so", "libuuid.so",
    "libgpg-error.so", "libgcrypt.so",
)


def _keep_binary(entry) -> bool:
    path_str = entry[0]
    if UNUSED.search(path_str) or UNUSED_PLATFORM.search(path_str):
        return False
    if LINUX:
        norm = path_str.replace("\\", "/")
        if "ctranslate2.libs/" not in norm and "onnxruntime" not in norm:
            name = Path(norm).name
            if name.startswith(_LINUX_ABI_EXCLUDE):
                return False
    return True


analysis.binaries = [one for one in analysis.binaries if _keep_binary(one)]
analysis.datas = [one for one in analysis.datas
                  if not UNUSED.search(one[0]) and not UNUSED_PLATFORM.search(one[0])]

program = EXE(PYZ(analysis.pure), analysis.scripts, [], exclude_binaries=True, name="Dash",
              console=False,
              icon=str(ROOT / "build/dash.icns") if MAC else (str(ROOT / "build/dash.ico") if WIN else None),
              version=str(ROOT / "build/version.txt") if WIN else None,
              entitlements_file=str(ROOT / "packaging/macos/entitlements.plist") if MAC else None)
folder = COLLECT(program, analysis.binaries, analysis.datas, name="Dash")

if MAC:
    app = BUNDLE(folder, name="Dash.app", icon=str(ROOT / "build/dash.icns"),
                 bundle_identifier="io.github.m-faizananwar.dash", version=VERSION, info_plist={
                     "CFBundleShortVersionString": VERSION,
                     "LSMinimumSystemVersion": "13.0",
                     "LSApplicationCategoryType": "public.app-category.productivity",
                     "NSHighResolutionCapable": True,
                     "NSMicrophoneUsageDescription":
                         "Dash turns what you say into text on this Mac. The sound never leaves it.",
                     "NSScreenCaptureUsageDescription":
                         "Dash uses this to hear the sound of your Mac and to read the part of the "
                         "screen you pick.",
                 })
