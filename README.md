<img src="website/app/icon.svg" width="72" alt="Dash">

# Dash

Dash is a free desktop app that listens to your computer, notices when someone asks a
question, and shows an answer you can say, using your own notes and résumé.

Use it to practise alone, in mock interviews, and in meetings where assistance is allowed.
**Many interviews forbid live help. Follow your interviewer's rules, and your local law on
listening to or recording a conversation.**

## What it does

- **Live**: turns speech into text on your computer, spots the question and answers it in a small window above your other apps.
- **Practice**: 64 questions in eight topics to answer out loud or in writing, with feedback.
- **From any app**: ask about selected text or a part of the screen with a shortcut.
- **Documents**: answers use your résumé, notes and code first.
- **History**: search, star and export earlier answers.

## Install

Dash runs on Windows 10 and 11, and as an early version on Macs with macOS 13 or newer. Download the installer from the
[latest release](https://github.com/m-faizananwar/dash/releases/latest) and open it.

The installer is not signed with a paid certificate, so Windows says “Windows protected your
PC” the first time. Press **More info**, then **Run anyway**. Do that only for a file from this
project's own releases.

On a Mac, drag Dash to Applications and open it. macOS says that it can't check the app. Go to
System Settings, Privacy & Security, and press **Open Anyway**. Nobody has used the Mac version day
to day yet, so please report what breaks.

## Run from source

Python 3.12 on Windows 10 or 11, or on a Mac:

```bash
pip install -r requirements.txt
python -m dash_app
```

The welcome screen asks for a key from Groq or Google Gemini, or uses Ollama on your own
computer. Keys are kept in Windows Credential Manager or in the Keychain of your Mac. Speech and search files (239 MB)
are downloaded once.

If you used the terminal version, choose your old `.env` file under Settings, General. It is
only read when you pick it.

## What goes where

| | |
| --- | --- |
| Sound | Stays on your computer. Turned into text, then thrown away. |
| Questions | Sent to the provider you chose, with matching passages from your documents. |
| Screenshots | Sent to that provider only when you press the shortcut. |
| Usage | Dash collects nothing and has no server. |

## Build the installer

```bash
pip install -r requirements-dev.txt
python packaging/build.py
```

This also needs [Inno Setup 7](https://jrsoftware.org/isinfo.php). The result lands in
`packaging/output`.

## Website

```bash
cd website
npm install
npm run dev            # http://localhost:3300
npm run build:local    # plain files in website/out, to look at on this computer
```

For the web, set `NEXT_PUBLIC_SITE_URL` to the address the site will have and use
`npm run build`. When a release is out, also set `NEXT_PUBLIC_RELEASED=yes`: the download
buttons start working. A film for the first page goes in `website/public/media` as
`product-film.mp4`, with captions in `product-film.vtt`. Keep it under 25 MB.

## Test

```bash
python -m pytest
python tools/demo.py             # Dash with sample data, no real key needed
python tools/mock_provider.py    # only the stand-in provider
```

`classifier/` holds the training code for the question check and `eval/` measures search.
Notes in `data/notes` can be added under Documents.

## Licence

MIT. Qt and PySide6 are used under the LGPL 3. `packaging/notices.py` collects the licences
of everything that ships in the installer.
