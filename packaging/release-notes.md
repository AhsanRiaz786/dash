Dash for Windows 10 and 11 (64-bit) and, as early versions, for Macs with macOS 13 or newer and Linux (`.AppImage` and `.deb`).

**New in 1.1.0**
- Dash for Linux, on Intel, AMD and ARM computers.
- Tabs, menus, dialogs, tooltips and messages open with a spring and fold away again. The chosen tab stretches to its new place.
- The page of a meeting slides in from the side of the tab you pick.
- In a long list, the arrow keys keep the chosen row in sight.
- "Less movement" in Settings, General, still turns all of it off.
- Dash can send a crash report when something breaks. It asks first, shows what is in it, and never sends your voice, questions, notes, files or keys.

Do you have 1.0.0? Dash offers this update by itself.
Did you install 1.1.0 before the crash reports came? It has the same number, so install this one over it once.

**What Dash does**
- It hears a question in a call, a class or a video, and shows a short answer beside it.
- It notices when a call starts and offers to listen. It knows Zoom, Teams, Google Meet, Webex, Discord, WhatsApp, Slack and more, in their apps and in the browser. It sees which app uses the microphone, not what is said.
- It writes notes of a meeting: your tasks, the decisions and the open questions.
- It helps you practise out loud, and writes what you say into any app.
- It turns speech into text on your own computer. You choose which AI service answers, or use Ollama on your own computer.
- Seven themes. The first steps are a small chat with Dash.
- A small tag stays at the edge of your screen, round or as a thin bar. It turns green when a call starts.

**Do you have a test version from before 1.0.0?** Those had higher numbers, up to 1.5.0, and can't update to this one by themselves. Install this one over yours once. Your settings, keys and history stay.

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

**Install on Linux**

Intel and AMD computers need Ubuntu 22.04, Debian 12 or a system as new as those. ARM needs Ubuntu 24.04 or as new.

1. **AppImage:** download the `.AppImage` file (`x86_64` or `aarch64`), run `chmod +x Dash-*.AppImage`, and open it. No `libfuse2` is needed.
2. **Debian / Ubuntu (`.deb`):** download the `.deb` file (`amd64` for x86_64, `arm64` for ARM64) and run `sudo apt install ./Dash-*.deb`. Launch Dash from your app menu or run `dash-desktop`.

Good to know on Linux:
- On Wayland your desktop asks once whether Dash may use its shortcuts. That needs GNOME 48, KDE Plasma or another desktop that offers it. Without it, use the tag at the edge of the screen.
- On Wayland, Dash copies what you dictate, and you paste it.
- Linux can't hide a window from screen sharing. If you share your whole screen, others see the answers.

The Linux version installs and opens in our automatic tests, but nobody has used it day to day yet. Tell us what breaks.

**Not tried yet**

The AI services and the speech services were tested against stand-ins, not yet with real keys for all of them. The bar and the glass theme have not been used day to day on a Mac or on Linux. If one of them does not work for you, tell us which one. Speech on your own computer does not depend on them.

**Good to know**

You need a key from one of the AI services, or Ollama on your own computer. Groq and Google Gemini have a free plan with limits.

On this computer Dash understands English. Speech services know more languages. Many interviews and exams do not allow live help, so ask first.

Each `.sha256` file holds the installer's fingerprint. Compare it in PowerShell with `Get-FileHash`, in the Terminal of a Mac with `shasum -a 256`, or on Linux with `sha256sum -c`.
