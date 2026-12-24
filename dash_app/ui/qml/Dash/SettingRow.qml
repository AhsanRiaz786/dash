import QtQuick

// One setting: its name and meaning on the left, its control on the right.
Item {
    id: root
    default property alias control: slot.data
    property string title: ""
    property string note: ""
    property string icon: ""
    property bool last: false
    property bool below: false        // the control needs the full width
    width: parent ? parent.width : 0
    implicitHeight: Math.max(words.implicitHeight, below ? 0 : slot.childrenRect.height) + (below ? slot.childrenRect.height + 12 : 0) + 28
    Column {
        id: words
        y: root.below ? 14 : (root.height - height) / 2
        width: root.below ? parent.width : parent.width - slot.childrenRect.width - 26
        spacing: 2
        Txt { width: parent.width; text: root.title; kind: "strong"; font.weight: Font.Medium }
        Txt { width: parent.width; text: root.note; kind: "small"; visible: root.note !== "" }
    }
    Item {
        id: slot
        width: root.below ? parent.width : childrenRect.width
        height: childrenRect.height
        x: root.below ? 0 : parent.width - width
        y: root.below ? words.height + 26 : (root.height - height) / 2
    }
    Rectangle { visible: !root.last; anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
}
