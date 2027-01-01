<img src=".github/icon.svg" width="72" alt="Dash">

# Dash

Dash is a free meeting assistant that stays out of the way. Someone asks a question in your
call, Dash finds the answer in your notes, and shows it in a small window at the side.

Use it in meetings where assistance is allowed, for study, and to practise interviews.
**Many interviews forbid live help. Follow your interviewer's rules, and your local law on
listening to or recording a conversation.**

## What it does

- **Live**: turns speech into text on your computer, spots the question, lets small talk pass, and answers it in a small window above your other apps.
- **Meetings**: with Take notes on, writes down your tasks, the decisions and what is still open, each with the sentence it comes from.
- **Your calls**: notices when a call starts and offers to listen. It sees which app uses the microphone, never what is said. On Windows it also looks at the title of the browser window to tell Google Meet from Teams, and forgets it at once.
- **Practice**: 64 questions in eight topics to answer out loud or in writing, with feedback.
- **From any app**: ask about selected text or a part of the screen, or speak and Dash types it for you. Every shortcut can be changed.
- **On your screen**: a small tag to start from, which you can throw to any edge, and a coloured frame while Dash listens.
- **Documents**: answers use your résumé, notes and code first.
- **Ask**: chat about your meetings, your documents or anything else. Earlier chats are in the menu, and you can search, star and export every answer.
- **The bar**: one small line in front of any app, with Ctrl+Alt+J. Ask there, and the answer opens above it.

## Install

Dash runs on Windows 10 and 11, and as an early version on Macs with macOS 13 or newer and on
Linux (`.AppImage` and `.deb`). Download the installer from the
[latest release](https://github.com/m-faizananwar/dash/releases/latest) and open it.

The installer is not signed with a paid certificate, so Windows says “Windows protected your
PC” the first time. Press **More info**, then **Run anyway**. Do that only for a file from this
project's own releases.

On a Mac, drag Dash to Applications and open it. macOS says that it can't check the app. Go to
System Settings, Privacy & Security, and press **Open Anyway**. Nobody has used the Mac version day
to day yet, so please report what breaks.

On Linux, download the `.AppImage` (`chmod +x Dash-*.AppImage`, no `libfuse2` needed) or install
the `.deb` package with `sudo apt install ./Dash-*.deb` and launch `dash-desktop`. System sound
uses PipeWire or PulseAudio; API keys are stored in GNOME Keyring or KWallet. On Wayland, global
shortcuts and screenshots use XDG Desktop Portals. Linux does not allow apps to hide windows from
screen sharing, so Dash says so plainly.

## Run from source

Python 3.12 on Windows 10 or 11, macOS, or Linux:

```bash
pip install -r requirements.txt
python -m dash_app
```

On Debian or Ubuntu, install `libportaudio2` and the Qt XCB runtime libraries (`libxcb-cursor0`,
`libpulse0`) first.

The welcome screen asks who writes your answers: one of nine AI services, another one you have a key for,
or Ollama on your own computer. Groq and Google Gemini have free plans. Keys are kept in Windows Credential Manager, the Keychain of your Mac, or your Linux system keyring. Speech and search files (239 MB)
are downloaded once.

If you used the terminal version, choose your old `.env` file under Settings, General. It is
only read when you pick it.

## What goes where

| | |
| --- | --- |
| Sound | Stays on your computer. Turned into text, then thrown away. If you choose a speech service, it goes to that company instead. Dash never saves it. |
| Questions | Sent to the provider you chose, with matching passages from your documents. |
| Meeting notes | With Take notes on, the text of the meeting is sent to that provider to write the notes. When you ask about a meeting, its notes go there again, with the transcript if you keep it. |
| Screenshots | Sent to that provider when you press the shortcut, or ask about your screen with that setting on. |
| New versions | When Dash opens, and once a day, it reads a small signed file on its website. Nothing about you is sent along. You can switch off that new versions go in by themselves. |
| Crash reports | Only if you say yes. Then Dash sends the kind of error, the place in the code, its version and your system to Sentry, which keeps it in the EU without your IP address. Never your voice, questions, notes, files or keys. You can stop any time under Settings, Privacy. |
| Usage | Dash collects nothing else. |

## Send out a new version

New versions are signed, and Dash takes no others. After the release is online, run
`python packaging/update_notice.py write --text "What is new." packaging/output/*` and put `packaging/output/update.json` on the website.
The file explains the soft, the quiet and the required kind.

## Build the installer

```bash
pip install -r requirements-dev.txt
python packaging/build.py
```

Windows needs [Inno Setup 7](https://jrsoftware.org/isinfo.php). Linux needs `dpkg-deb` plus
pinned `appimagetool` and `type2-runtime` under `packaging/tools/` (see
`.github/workflows/installers.yml`). The result lands in `packaging/output`.

## Test

```bash
python -m pytest
python tools/demo.py             # Dash with sample data, no real key needed
python tools/mock_provider.py    # only the stand-in provider
```

On headless Linux, set `QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software`.

`classifier/` holds the training code for the question check and `eval/` measures search.
Notes in `data/notes` can be added under Documents.

## Licence

Dash is free to use, at home and at work. You may read its code, but not copy, change, sell or
publish it: see [LICENSE](LICENSE). The code from before 30 December 2026,
with the tags v1.0.0 and v1.0.1, came out under the MIT licence and keeps it. The release
Dash 1.0.0 has the tag v1.0, and 1.1.0 has the tag v1.1.

Qt and PySide6 are used under the LGPL 3. `packaging/notices.py` collects the licences
of everything that ships in the installer.
