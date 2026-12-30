import QtQuick

// Crash reports on or off, first thing on the privacy page. One press each way. When they are
// switched off the puff is sad for a moment, and says that it is fine.
Group {
    id: root
    title: "Help make Dash better"; icon: "heart"
    property bool open: false
    property string face: "idle"
    function turn(on) {
        Prefs.set("help.reports", on)
        Prefs.set("help.asked", true)
        face = on ? "success" : "gloomy"
        next.restart()
    }
    Timer {
        id: next
        interval: root.face === "success" ? 2600 : 1300
        onTriggered: { const to = { gloomy: "crying", crying: "success", success: "idle" }[root.face]; if (!to) return; root.face = to; if (to !== "idle") restart() }
    }
    Item {
        width: parent.width; height: Math.max(92, said.height + 30)
        Puff { id: puff; size: 74; anchors.verticalCenter: parent.verticalCenter; looks: false; mode: root.face }
        Column {
            id: said
            anchors { left: puff.right; leftMargin: 14; right: flip.left; rightMargin: 24; verticalCenter: parent.verticalCenter }
            spacing: 2
            Txt { width: parent.width; kind: "strong"; font.weight: Font.Medium; text: "Send crash reports" }
            Txt {
                width: parent.width; kind: "small"
                text: ["gloomy", "crying"].includes(root.face) ? "They are off now." : root.face === "success" ? (Prefs.v.help_reports ? "Thank you. You just made Dash better." : "No worries. We’ve got your back anyway.")
                    : "Only when something breaks. Never your voice, questions, notes or keys."
            }
        }
        Flip { id: flip; anchors { right: parent.right; verticalCenter: parent.verticalCenter } name: "Send crash reports"; on: Prefs.v.help_reports; onToggled: v => root.turn(v) }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
    }
    SettingRow { last: true; title: "See what is sent"; note: "A real example."; Push { small: true; text: root.open ? "Hide" : "Show"; icon: "eye"; onClicked: root.open = !root.open } }
    Fold { width: parent.width; open: root.open; Column { width: parent.width; bottomPadding: 14; SentReport { width: parent.width } } }
}
