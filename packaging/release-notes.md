Dash for Windows 10 and 11, 64-bit.

**New in 1.0.1**
- Settings, Answer window: choose whether others see the answer window when you share your screen. It is visible until you turn that off, and some programs may still show it. Follow the rules of the call you are in.
- Answers appear when Dash starts together with Windows, also before you open its main window.

If you have 1.0.0, install this one over it. Your settings, keys and history stay.

**Install**

1. Download the file that ends in `-setup.exe` and open it.
2. Windows says “Windows protected your PC”, because the installer has no paid certificate yet. Press **More info**.
3. Press **Run anyway**, then **Install**. No administrator is needed.
4. Dash opens and helps you set it up. It downloads its speech files once (239 MB), and you can go on while it does.

You need a key from Groq or Google Gemini (both have a free plan with limits), or Ollama on your own computer.

Dash understands English for now. Many interviews and exams do not allow live help, so ask first.

The `.sha256` file holds the installer's fingerprint. Compare it in PowerShell with `Get-FileHash`.
