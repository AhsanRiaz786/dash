import QtQuick

// What the coach says about one answer. Two short notes, and then, largest, the sentence to take along.
Column {
    id: root
    property var found: ({})
    property bool shown: true
    property bool whole: true            // everything has arrived
    property string cover: ""
    property bool dense: false           // one of several, after an interview
    readonly property bool pair: !!found.worked && !!found.improve && width > 560
    spacing: dense ? 14 : 18
    Flow {
        width: parent.width; spacing: 26
        Repeater {
            model: [["worked", "What worked", "check", "done"], ["improve", "What to change", "pencil", "warmInk"]]
            Rise {
                id: part
                required property var modelData
                required property int index
                width: root.pair ? (root.width - 26) / 2 : root.width; order: index * 2; shown: root.shown
                visible: !!root.found[modelData[0]]
                Column {
                    width: part.width; spacing: 6
                    Row { spacing: 9; Chip { width: 24; height: 24; radius: 8; name: part.modelData[2]; tone: Theme.c[part.modelData[3]] } Txt { text: part.modelData[1]; kind: "strong"; anchors.verticalCenter: parent.verticalCenter } }
                    Even { width: parent.width; text: root.found[part.modelData[0]] ?? ""; color: Theme.c.soft; font.pixelSize: 15 }
                }
            }
        }
    }
    Rise {
        id: take
        width: parent.width; order: 4; shown: root.shown && !!root.found["try"]; visible: shown
        Rectangle {
            width: take.width; height: line.y + line.height + (root.dense ? 18 : 24)
            radius: Theme.c.plump ? 32 : 20; color: Theme.c.tint
            border { width: 1; color: Qt.alpha(Theme.c.brand, 0.22) }
            Row { x: root.dense ? 20 : 24; y: root.dense ? 15 : 20; spacing: 9; Icon { name: "message-circle"; size: 17; color: Theme.c.warmInk; anchors.verticalCenter: parent.verticalCenter } Txt { text: "Try saying"; kind: "label"; color: Theme.c.warmInk; anchors.verticalCenter: parent.verticalCenter } }
            CopyPush { anchors { right: parent.right; rightMargin: 14; top: parent.top; topMargin: root.dense ? 7 : 12 } value: root.found["try"] ?? "" }
            Even { id: line; x: root.dense ? 20 : 24; y: root.dense ? 42 : 50; width: parent.width - x * 2; text: root.found["try"] ?? ""; kind: "title"; font { pixelSize: root.dense ? 17 : text.length > 200 ? 18 : 22; weight: Font.Medium } lineHeight: 1.26; color: Theme.c.ink }
        }
    }
    Even { visible: root.whole && root.cover !== ""; width: parent.width; kind: "small"; text: "A strong answer covers " + root.cover.replace(/^[A-Z](?=[a-z ])/, one => one.toLowerCase()) + "." }
}
