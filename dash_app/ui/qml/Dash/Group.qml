import QtQuick

// A titled card of settings.
Column {
    id: root
    default property alias rows: list.data
    property string title: ""
    property string icon: ""
    property string note: ""
    width: parent ? parent.width : 0
    spacing: 10
    Row {
        spacing: 9
        Chip { name: root.icon; width: 22; height: 22; radius: 7 }
        Txt { text: root.title; kind: "heading"; anchors.verticalCenter: parent.verticalCenter }
    }
    Txt { visible: root.note !== ""; width: parent.width; text: root.note; kind: "small" }
    Panel {
        width: parent.width
        pad: 0
        implicitHeight: list.implicitHeight + 8
        Column { id: list; x: 20; y: 4; width: parent.width - 40 }
    }
}
