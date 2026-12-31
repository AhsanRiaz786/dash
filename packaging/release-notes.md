Dash for Windows 10 and 11, 64-bit, and an early version for Macs with macOS 13 or newer.

**New in 1.3.0**
- Ask: chat about your meetings, your documents or anything else. Earlier chats stay, and you can go on with them.
- Every meeting has a page of its own with its notes, its transcript and the answers Dash gave. Ask about just that meeting there.
- Switch on Full transcript to keep every word. Copy a meeting, or save it as a file.
- Search also looks in what was said.
- The answer window scrolls back to earlier answers, and opens on the screen where your mouse is.
- The tag on the edge opens smoothly, and many meetings open quickly.
- History is now under Ask, All answers.
- Fixed: every answer in History showed a coloured star.

When you ask about a meeting, its notes go to the AI you chose, with the transcript if you keep it. With Ollama on your own computer they stay there.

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
