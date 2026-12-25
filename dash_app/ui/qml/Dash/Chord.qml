import QtQuick

// A shortcut drawn as keys.
Row {
    id: root
    property string chord: ""
    property var pal: Theme.c
    property bool struck: false
    readonly property var parts: Desk.mac ? Desk.pretty(chord).split("") : Desk.pretty(chord).split("+")
    spacing: 4
    Accessible.role: Accessible.StaticText
    Accessible.name: chord
    Repeater {
        model: root.parts
        Rectangle {
            required property string modelData
            width: Math.max(24, word.implicitWidth + 13); height: 24; radius: 7
            color: root.pal.raised
            border { width: 1; color: root.struck ? root.pal.bad : root.pal.line }
            Rectangle { x: 1; width: parent.width - 2; height: 2; radius: 1; y: parent.height - 3; color: root.pal.line; opacity: 0.7 }
            Txt { id: word; Accessible.ignored: true; anchors.centerIn: parent; anchors.verticalCenterOffset: -1; text: parent.modelData; kind: "label"; font.pixelSize: 12; color: root.pal.ink; wrapMode: Text.NoWrap }
        }
    }
}
