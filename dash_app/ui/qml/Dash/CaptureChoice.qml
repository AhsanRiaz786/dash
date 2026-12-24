import QtQuick

// Whether people you share your screen with see the overlay. Said plainly.
Group {
    title: "When you share your screen"; icon: "monitor"
    SettingRow {
        last: true
        title: Desk.mac ? "Show the overlay to others" : "Others see the overlay"
        note: Desk.mac ? "On: it appears in screen sharing and recordings, like any window. Off: macOS leaves it out of most of them. Always follow the rules of the call you are in."
                       : "On Windows it appears in screen sharing and recordings, like any window. Hide it with its shortcut when you do not want it there."
        Flip { visible: Desk.mac; name: "Show the overlay to others"; on: Prefs.v.overlay_in_capture; onToggled: v => Prefs.set("overlay.in_capture", v) }
    }
}
