import QtQuick

// Click, then press the new shortcut. Escape keeps the old one, Backspace turns it off.
Item {
    id: root
    property string name: ""
    property string title: ""
    property bool waiting: false
    property string message: ""
    readonly property string chord: Prefs.v["hotkey_" + name]
    readonly property bool taken: Desk.failed.includes(name)
    implicitWidth: 176
    implicitHeight: 36
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: title + ", " + (chord || "off")
    Accessible.onPressAction: root.start()
    function start() { waiting = true; message = ""; forceActiveFocus(); Desk.release() }
    function stop() { if (waiting) { waiting = false; Desk.claim() } }
    onActiveFocusChanged: if (!activeFocus) stop()
    Keys.onPressed: event => {
        if (!waiting) { if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) { start(); event.accepted = true } return }
        event.accepted = true
        if (event.key === Qt.Key_Escape) { stop(); return }
        if (event.key === Qt.Key_Backspace || event.key === Qt.Key_Delete) { Prefs.set("hotkey." + name, ""); stop(); return }
        const next = Desk.chord(event.key, event.modifiers)
        if (!next) { message = [Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta].includes(event.key) ? "" : "Add Ctrl or Alt"; return }
        waiting = false; Prefs.set("hotkey." + name, next); Desk.claim()
    }
    FocusRing { target: root; radius: 13 }
    Rectangle {
        anchors.fill: parent; radius: 10
        color: root.waiting ? Theme.c.tint : mouse.containsMouse ? Theme.c.raised : "transparent"
        border { width: root.waiting ? 2 : 1; color: root.waiting ? Theme.c.brand : root.taken ? Theme.c.bad : mouse.containsMouse ? Theme.c.line : "transparent" }
        Behavior on color { ColorAnimation { duration: Theme.ms(140) } }
    }
    Txt { visible: root.waiting || root.chord === ""; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } kind: "label"; color: root.waiting ? Theme.c.brand : Theme.c.faint; text: root.waiting ? root.message || "Press the new keys" : "Off" }
    Chord { visible: !root.waiting && root.chord !== ""; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } chord: root.chord; struck: root.taken }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.waiting ? root.stop() : root.start() }
    Hint { text: root.taken ? "Another app uses this shortcut. Choose a different one." : "Click to change. Backspace turns it off."; shown: mouse.containsMouse && !root.waiting }
}
