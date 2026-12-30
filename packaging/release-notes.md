Dash for Windows 10 and 11, 64-bit, and an early version for Macs with macOS 13 or newer.

**New in 1.2.0**
- Speak into any app: press the shortcut, talk, and Dash types it where your cursor is.
- A small tag on the edge of the screen starts it. Throw it to any edge, or switch it off.
- A coloured frame shows when Dash listens. It can be switched off too.
- Choose who turns speech into text: this computer, or one of eight speech services with your own key. Services know more languages.
- When a speech service drops out, Dash connects again, and this computer takes over if it has the speech files.
- If you allow it, Dash learns the names on your screen and spells them right.
- Open tasks from earlier meetings show before you start the next one.
- Dash opens with its mascot, and pages flow in.
- Fixed: Practice forgot a half-written answer after a recording.

If you have an older version, install this one over it. Your settings, keys and history stay.

**Install on Windows**

1. Download the file that ends in `-setup.exe` and open it.
2. Windows says “Windows protected your PC”, because the installer has no paid certificate yet. Press **More info**.
3. Press **Run anyway**, then **Install**. No administrator is needed.
4. Dash opens and helps you set it up. It downloads its speech files once (239 MB), and you can go on while it does.

**Install on a Mac**
1. Download the file for your Mac: `apple-silicon` for M1 and newer, `intel` for older ones. The Apple menu, About This Mac, says which one you have.
2. Open the file, drag Dash to Applications and open it from there. macOS says that it can't check the app.
3. Go to System Settings, Privacy & Security, and press **Open Anyway**.

The Mac version installs and opens in our automatic tests, but nobody has used it day to day yet. Tell us what breaks.

**Not tried yet**

The speech services were tested against stand-ins, not yet with real keys. If one of them does not work for you, tell us which one. Speech on your own computer does not depend on them.

**Good to know**

You need a key from Groq or Google Gemini (both have a free plan with limits), or Ollama on your own computer.

On this computer Dash understands English. Speech services know more languages. Many interviews and exams do not allow live help, so ask first.

Each `.sha256` file holds the installer's fingerprint. Compare it in PowerShell with `Get-FileHash`, or in the Terminal of a Mac with `shasum -a 256`.
