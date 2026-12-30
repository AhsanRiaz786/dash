Dash for Windows 10 and 11, 64-bit, and an early version for Macs with macOS 13 or newer.

**New in 1.1.0**
- Take notes: after a meeting you see your own tasks, the tasks of others, the decisions and the open questions. Each one shows the sentence it comes from. It is off until you switch it on.
- Ordinary meeting questions get an answer too, such as “When is the next release?”. Small talk is left alone.
- Write down names and special words under Settings, Listening, and Dash spells them right more often.
- If you allow it, a question about your screen takes a picture of it along.
- Answers start sooner after a question.
- From now on Dash updates itself: a new version goes in when you close Dash. Only versions signed by its maker are accepted, and Settings, General has a switch.
- Fixed on Macs with macOS 15: Dash could not hear the sound of the computer.
- New icons, clearer tabs, and light on cards and fields.
- New terms: Dash stays free at home and at work, but may not be copied, changed or sold. See the licence. Versions 1.0.0 and 1.0.1 keep the MIT licence.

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

**Good to know**

You need a key from Groq or Google Gemini (both have a free plan with limits), or Ollama on your own computer.

Dash understands English for now. Many interviews and exams do not allow live help, so ask first.

Each `.sha256` file holds the installer's fingerprint. Compare it in PowerShell with `Get-FileHash`, or in the Terminal of a Mac with `shasum -a 256`.
