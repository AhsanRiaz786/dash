import QtQuick

// A tray with a heading that holds one white sheet: settings, lists, anything that belongs together.
Rectangle {
    id: root
    default property alias inside: slot.data
    property alias aside: side.data      // stands at the end of the heading
    property string title: ""
    property string icon: ""
    property string note: ""
    property string foot: ""
    property real pad: 0
    readonly property real sheet: 5
    width: parent ? parent.width : 0
    implicitHeight: head.height + board.height + (foot ? end.height + 22 : sheet)
    radius: Theme.radius + sheet
    color: Theme.c.glass ? "transparent" : Theme.c.tray
    border { width: Theme.c.glass ? 0 : 1; color: Theme.c.line }
    Glass { radius: root.radius; color: Theme.c.tray; much: 0.5; lens: 22 }
    opacity: 0.15 + 0.85 * Math.min(1, seen.part)
    transform: Translate { y: (1 - seen.part) * 46 }
    Seen { id: seen }
    Item {
        id: head
        width: parent.width; height: Math.max(48, words.height + 26, side.childrenRect.height + 18)
        Chip { id: chip; x: 16; y: 14; name: root.icon; width: 26; height: 26 }
        Column {
            id: words
            anchors { left: chip.right; leftMargin: 10; right: side.left; rightMargin: 12 }
            y: 14; spacing: 3
            Txt { width: parent.width; text: root.title; kind: "heading" }
            Txt { visible: root.note !== ""; width: parent.width; text: root.note; kind: "small" }
        }
        Item { id: side; width: childrenRect.width; height: childrenRect.height; anchors { right: parent.right; rightMargin: 12 } y: (51 - height) / 2 }
    }
    Panel {
        id: board
        x: root.sheet; y: head.height; width: parent.width - root.sheet * 2; pad: root.pad
        implicitHeight: slot.childrenRect.height + root.pad * 2
        height: implicitHeight
        Item { id: slot; width: parent.width; height: childrenRect.height }
    }
    Txt { id: end; visible: root.foot !== ""; x: 17; y: board.y + board.height + 9; width: parent.width - 34; text: root.foot; kind: "small" }
}
