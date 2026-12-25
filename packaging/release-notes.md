Dash for Windows 10 and 11, 64-bit.

1. Download the file that ends in `-setup.exe` and open it.
2. Windows says “Windows protected your PC”, because the installer has no paid certificate yet. Press **More info**.
3. Press **Run anyway**, then **Install**. No administrator is needed.
4. Dash opens and helps you set it up. It downloads its speech files once (239 MB), and you can go on while it does.

You need a key from Groq or Google Gemini (both have a free plan with limits), or Ollama on your own computer.

Dash understands English for now. Many interviews and exams do not allow live help, so ask first.

The `.sha256` file holds the installer's fingerprint. Compare it in PowerShell with `Get-FileHash`.
