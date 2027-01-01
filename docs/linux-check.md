# Checking Dash on a real Linux desktop

The GitHub workflow builds the `.AppImage` and `.deb` packages for x86_64 (Ubuntu 22.04 / Debian 12
and newer) and ARM64 (Ubuntu 24.04 and newer), runs the test suite, and opens both packaged copies
with `--self-test`. Go through this list once on a real Linux desktop (Wayland and X11) before
publishing.

1. **Install**:
   - `.deb`: run `sudo apt install ./Dash-*-linux-amd64.deb` (or `arm64`). Verify `which dash` is
     still `/usr/bin/dash` (POSIX shell) and `dash-desktop` launches Dash from the app menu and CLI.
   - `.AppImage`: run `chmod +x Dash-*-linux-x86_64.AppImage` and open it without installing
     `libfuse2`.
2. **Welcome & Keyring**: go through setup with a real key. Confirm the key is stored in GNOME
   Keyring or KWallet (`org.freedesktop.secrets`), and that removing it in Dash deletes it from the
   keyring.
   Lock the keyring and start Dash again: its window opens first, and the desktop asks for the
   password once.
3. **Sound**: choose Computer sound, press Check and play a video or call on PipeWire or PulseAudio.
   The ring must react. Choose Microphone, press Check and speak; the ring must react again.
4. **Call detection**: start a microphone call in Zoom, Slack, Discord, or Google Meet in Chrome or
   Firefox. Confirm Dash detects the call, turns the edge tag green, and offers to listen once.
5. **Global shortcuts & dictation**:
   - On **X11**: press `Alt+Super+L` from another app, select text and press `Alt+Super+G`, test
     `Alt+Super+W` (dictation paste), `Alt+Super+J` (the bar), `Alt+Super+I` (region), and
     `Alt+Super+9` (full screen). Verify `Alt+Super+[` / `]` switch answers.
   - On **Wayland** (GNOME 48+, KDE Plasma 5.27+/6, Hyprland, COSMIC): accept the desktop shortcut
     prompt once, verify shortcuts fire from another app, test **Configure shortcuts** in Settings,
     and confirm dictation copies to the clipboard with a plain notice.
   - Confirm `Ctrl+Alt+L` still locks your screen and `Super+Alt+Left/Right` still switch workspaces.
6. **Screen capture**: on Wayland, verify the screenshot portal prompt does not freeze Dash and the
   answer window stays hidden while the capture is taken.
   With two screens, choose a part of the second one and check that the picture shows that part.
   Look in your Pictures folder: no screenshot from Dash may stay there.
7. **Answer window honesty**: under Settings, Answer window, confirm the toggle stays locked on with
   the note explaining that Linux does not hide windows from screen sharing.
   On Wayland, click another window and check that the answer window stays above it, and that the
   small tag sits at the edge where you put it. Dash draws through XWayland there for this reason.
8. **Themes, bar & crash reports**: switch through the seven themes (including Liquid Glass), open
   the floating bar (`Alt+Super+J`), and confirm crash reporting stays off until you opt in.
9. **Tray & autostart**: test on a desktop with a tray (KDE, XFCE, GNOME with AppIndicator) and on
   vanilla GNOME without a tray (closing the window should quit cleanly rather than stranding Dash).
   Enable Start when I sign in, log out and back in, and confirm Dash launches quietly (`--hidden`).
10. **Reduce motion**: turn off animations in GNOME or KDE, reopen Dash, and confirm animations stop.
11. **Remove**: purge the `.deb` with `sudo apt purge dash-desktop` and confirm `/opt/dash-desktop`
    and `/usr/bin/dash-desktop` are gone. User data stays in `~/.local/share/dash` until deleted.
