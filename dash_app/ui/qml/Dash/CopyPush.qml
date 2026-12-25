import QtQuick

// Copies, then says so for a moment.
IconPush {
    id: root
    property string value: ""
    property bool done: false
    icon: done ? "check" : "copy"
    hint: done ? "Copied" : "Copy"
    ink: done ? pal.brand : pal.soft
    size: chip ? 36 : 30
    iconSize: chip ? 16 : 15
    enabled: value !== ""
    onClicked: { Desk.copy(value); done = true; reset.restart() }
    Timer { id: reset; interval: 1600; onTriggered: root.done = false }
}
