import QtQuick

// Whether people you share your screen with see the answer window. Said plainly.
Group {
    title: "When you share your screen"; icon: "monitor"
    SettingRow {
        last: true
        title: Desk.mac ? "Show the answer window to others" : "Others see the answer window"
        note: Desk.mac ? "On: it appears in screen sharing and recordings, like any window. Off: macOS leaves it out of most of them. Always follow the rules of the call you are in."
                       : "On Windows it appears in screen sharing and recordings, like any window. Hide it with its shortcut when you do not want it there."
        Flip { visible: Desk.mac; name: "Show the answer window to others"; on: Prefs.v.overlay_in_capture; onToggled: v => Prefs.set("overlay.in_capture", v) }
    }
}
