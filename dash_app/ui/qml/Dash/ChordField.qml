import QtQuick

// Click, then press the new shortcut. Escape keeps the old one, Backspace turns it off.
Item {
    id: root
    property string name: ""
    property string title: ""
    property bool waiting: false
    property string message: ""
    readonly property string chord: Prefs.v["hotkey_" + name]
    readonly property bool taken: chord !== "" && Desk.failed.includes(name)
    readonly property string twin: Desk.clashes[name] ?? ""     // the other shortcut with the same keys
    implicitWidth: !taken || waiting ? 176 : twin ? 246 : 312
    implicitHeight: 36
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: title + ", " + (chord || "off")
    Accessible.onPressAction: root.start()
    function start() { waiting = true; message = ""; forceActiveFocus(); Desk.release() }
    function stop() { if (waiting) { waiting = false; Desk.claim() } }
    onActiveFocusChanged: if (!activeFocus) stop()
    // Every shortcut is let go while a new one is typed, so always take them back.
    Component.onDestruction: if (waiting) Desk.claim()
    Connections { target: root.Window.window; function onVisibleChanged() { root.stop() } function onActiveChanged() { if (!root.Window.window.active) root.stop() } }
    Keys.onPressed: event => {
        if (!waiting) { if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) { start(); event.accepted = true } return }
        event.accepted = true
        if (event.key === Qt.Key_Escape) { stop(); return }
        if (event.key === Qt.Key_Backspace || event.key === Qt.Key_Delete) { Prefs.set("hotkey." + name, ""); stop(); return }
        const next = Desk.chord(event.key, event.modifiers)
        if (!next) { message = [Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta].includes(event.key) ? "" : Desk.mac ? "Use two, like ⌘ and ⇧" : Desk.linux ? "Use two, like Alt+Super" : "Use two, like Ctrl+Alt"; return }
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
    Chord { visible: !root.waiting && root.chord !== ""; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } chord: root.chord }
    Tag { visible: root.taken && !root.waiting; x: 9; anchors.verticalCenter: parent.verticalCenter; tone: "bad"; text: root.twin ? "Used twice" : "Taken by another app" }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.waiting ? root.stop() : root.start() }
    Hint { text: root.taken ? (root.twin ? "Dash already uses these keys for: " + Words.shortcut(root.twin) + "." : "Another app uses this shortcut. Choose a different one.") : "Click to change. Backspace turns it off."; shown: mouse.containsMouse && !root.waiting }
}
