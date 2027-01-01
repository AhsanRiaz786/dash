import QtQuick

// Whether people you share your screen with see the answer window. Said plainly.
Group {
    title: "When you share your screen"; icon: "monitor"
    SettingRow {
        last: true
        title: "Show the answer window to others"
        note: Desk.can_hide_overlay
            ? "On: it appears in screen sharing and recordings, like any window. Off: " + (Desk.mac ? "macOS" : "Windows") + " leaves it out of most of them. Always follow the rules of the call you are in."
            : "Linux does not let apps hide windows from screen sharing or recordings. The answer window stays visible to others. Always follow the rules of the call you are in."
        enabled: Desk.can_hide_overlay
        Flip { name: "Show the answer window to others"; on: Desk.can_hide_overlay ? Prefs.v.overlay_in_capture : true; onToggled: v => Prefs.set("overlay.in_capture", v) }
    }
}
