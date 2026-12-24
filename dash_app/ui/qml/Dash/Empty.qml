import QtQuick

// Nothing here yet: why, and what to do about it.
Column {
    id: root
    property string icon: ""
    property string title: ""
    property string note: ""
    default property alias extra: slot.data
    spacing: 8
    Voice { anchors.horizontalCenter: parent.horizontalCenter; width: 120; height: 14; bars: 9; thick: 3; ink: Theme.c.line }
    Item { width: 1; height: 4 }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; text: root.title; kind: "heading"; horizontalAlignment: Text.AlignHCenter }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(root.width, 380); text: root.note; color: Theme.c.soft; horizontalAlignment: Text.AlignHCenter }
    Item { width: 1; height: 4 }
    Item { id: slot; anchors.horizontalCenter: parent.horizontalCenter; width: childrenRect.width; height: childrenRect.height }
}
