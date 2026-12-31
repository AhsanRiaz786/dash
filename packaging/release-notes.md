Dash for Windows 10 and 11, 64-bit, and an early version for Macs with macOS 13 or newer.

**New in 1.4.0**
- The bar: press Ctrl+Alt+J in any app, and Dash opens as one small line in front of it. The answer opens above it.
- Nine AI services to choose from: Groq, Gemini, OpenAI, Claude, OpenRouter, DeepSeek, OpenCode, Cohere Command and Command Code. Ollama and your own server still work. Dash shows where to get each key.
- Switch the AI or the model right where you type.
- When an answer fails, Dash says why and what helps: a refused key, a used up limit, no credit, no connection or a model that is gone.
- Your chats are in the menu. Rename, pin or delete them, or start one that is not saved.
- Answers scroll like a chat.
- Liquid Glass, a new theme with drops, bubbles and glass.
- A new first start that asks for your name, what you need and how Dash should look.
- A profile page, a start page with likely next steps, and settings in three groups.
- Pages open without waiting, and the menu folds to its icons.
- A button in the menu when a new version is ready.
- Dash on a Mac can put in new versions by itself.

If you have an older version, install this one over it. Your settings, keys and history stay.

**You have Dash on a Mac already?** Versions up to 1.3.0 only close when you press Update now. Install 1.4.0 by hand this once, as described below. From then on Dash updates itself.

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

The AI services and the speech services were tested against stand-ins, not yet with real keys for all of them. The bar and the glass theme have not been used day to day on a Mac. If one of them does not work for you, tell us which one. Speech on your own computer does not depend on them.

**Good to know**

You need a key from one of the AI services, or Ollama on your own computer. Groq and Google Gemini have a free plan with limits.

On this computer Dash understands English. Speech services know more languages. Many interviews and exams do not allow live help, so ask first.

Each `.sha256` file holds the installer's fingerprint. Compare it in PowerShell with `Get-FileHash`, or in the Terminal of a Mac with `shasum -a 256`.
