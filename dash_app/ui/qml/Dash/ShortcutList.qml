import QtQuick

// Every shortcut with what it does.
Column {
    id: root
    property var pal: Theme.c
    property bool short_: false
    readonly property var all: Words.shortcuts
    spacing: 7
    Repeater {
        model: root.short_ ? root.all.slice(0, 10) : root.all
        Item {
            id: row
            required property var modelData
            width: root.width; height: 26
            Txt { pal: root.pal; text: row.modelData[1]; font.pixelSize: 13; color: root.pal.soft; anchors.verticalCenter: parent.verticalCenter }
            Chord { pal: root.pal; anchors { right: parent.right; verticalCenter: parent.verticalCenter } chord: Prefs.v["hotkey_" + row.modelData[0]] }
        }
    }
}
