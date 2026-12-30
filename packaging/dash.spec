# Builds the app folder (Windows) or Dash.app (macOS).
# Run packaging/build.py instead of calling this file yourself.

import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).parent
MAC = sys.platform == "darwin"
VERSION = re.search(r'"(.+)"', (ROOT / "dash_app/__init__.py").read_text().split("__version__")[1])[1]

datas = [(str(ROOT / "dash_app/assets"), "dash_app/assets"),
         (str(ROOT / "dash_app/ui/qml"), "dash_app/ui/qml"),
         (str(ROOT / "build/LICENCES.txt"), "."),
         *collect_data_files("faster_whisper")]
hidden = ["keyring.backends.macOS" if MAC else "keyring.backends.Windows", "websockets.sync.client"]
# The media decoder and the tools for making models never run in the app.
excluded = ["av", "hf_xet", "tkinter", "PIL", "matplotlib", "torch", "pytest", "IPython", "pandas", "scipy",
            "onnxruntime.quantization", "onnxruntime.transformers", "onnxruntime.tools",
            "numpy.f2py", "numpy.testing", "unittest", "pydoc", "PySide6.QtDesigner"]

analysis = Analysis([str(ROOT / "dash_app/__main__.py")], pathex=[str(ROOT)], datas=datas,
                    hiddenimports=hidden, excludes=excluded, noarchive=False, optimize=1)

# Qt parts the interface does not use. Everything here was checked by running the app without it.
UNUSED = re.compile(r"""(
    PySide6[/\\](Qt[/\\])?(translations|resources|metatypes|typesystems|glue|include|scripts)[/\\]
  | qml[/\\](QtTest|QtNetwork|QtQml[/\\]XmlListModel|QtQuick[/\\](Particles|Pdf|Scene2D|Scene3D
      |Timeline|VirtualKeyboard|LocalStorage|VectorImage|tooling|NativeStyle
      |Controls[/\\](Fusion|FluentWinUI3|Imagine|Material|Universal|Windows|macOS|iOS|designer)))
  | Qt6?(Pdf|Quick3D|VirtualKeyboard|Test|Designer|QuickTest|QuickParticles|QuickTimeline|Concurrent
      |QuickControls2(Fusion|FluentWinUI3|Imagine|Material|Universal|Windows)
      |QmlLocalStorage|QmlXmlListModel|QuickVectorImage|Sql)\w*\.
  | plugins[/\\](qmltooling|sqldrivers|designer|generic|networkinformation|platforminputcontexts)
  | opengl32sw\.dll
)""", re.VERBOSE)
analysis.binaries = [one for one in analysis.binaries if not UNUSED.search(one[0])]
analysis.datas = [one for one in analysis.datas if not UNUSED.search(one[0])]

program = EXE(PYZ(analysis.pure), analysis.scripts, [], exclude_binaries=True, name="Dash",
              console=False, icon=str(ROOT / f"build/dash.{'icns' if MAC else 'ico'}"),
              version=None if MAC else str(ROOT / "build/version.txt"),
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
