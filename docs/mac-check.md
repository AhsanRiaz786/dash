# Checking Dash on a real Mac

The GitHub workflow builds the app for Apple silicon and Intel, runs the tests and opens the
finished app. It can't press buttons in macOS dialogs, so go through this list once on a Mac
with macOS 13 or newer before publishing.

1. Open the disk image and drag Dash to Applications. Open it. Without a paid certificate macOS
   refuses the first time: go to System Settings, Privacy & Security, and choose Open Anyway.
2. Go through the welcome with a real key. Under Controls, press Allow for each permission. Dash
   must appear in both lists. Open Dash again after the screen permission.
3. Sound: choose Computer sound, press Check and play a video. The ring must bend with the voice.
   Choose Microphone, press Check and answer the system's question. The ring must bend again.
4. Press ⌃⌘L in another app, play a question, and wait for the answer in the answer window.
5. Select text in Safari and press ⌃⌘G. The answer must match, and the clipboard must be unchanged.
6. Press ⌃⌘I and drag a box, then ⌃⌘9 for the whole screen, on each display you have.
7. Tap ⌘ twice. The last answer must come back. Type ⌘C, ⌘V quickly. It must not.
8. Put another app in full screen. The answer window must stay above it without taking the keyboard.
9. Settings, Answer window: turn "Show the answer window to others" off and on, and look at a screen recording.
10. Turn on Start when I sign in, sign out and in. Dash must wait in the menu bar without a window.
11. Close the window, click the Dock icon (the window returns), then press ⌘Q (Dash leaves).
12. Turn on Reduce motion in macOS, open Dash again. Nothing may move, and everything must be there.
13. Remove a key under Settings, AI account. It must be gone from Keychain Access (search for Dash).
14. Drag Dash to the Bin. What stays is `~/Library/Application Support/Dash`; deleting it removes
    settings, documents and history.
15. Save a key, then close and open Dash twice. The Mac may ask for its password once. After Always Allow it
    must stay quiet, also after an update.
16. Take the screen permission away and ask about a part of the screen three times. System Settings opens
    once, and after that Dash only says what to do.
17. Start a call in an app and one in a browser. The tag must offer to listen within 10 seconds. End the call
    while Dash listens. Within a minute it must ask whether the call is over.
