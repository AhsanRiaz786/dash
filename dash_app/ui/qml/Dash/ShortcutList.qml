import QtQuick

// Every shortcut with what it does.
Column {
    id: root
    property var pal: Theme.c
    property bool short_: false
    readonly property var all: [
        ["listen", "Start or stop listening"], ["text", "Ask about the selected text"], ["region", "Ask about part of the screen"],
        ["screen", "Ask about the whole screen"], ["back", "Earlier answer"], ["forward", "Later answer"], ["pin", "Keep answers open"],
        ["hide", "Show or hide the overlay"], ["clear", "Start fresh"], ["help", "Show this list"], ["groq", "Use Groq first"], ["gemini", "Use Gemini first"]]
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
