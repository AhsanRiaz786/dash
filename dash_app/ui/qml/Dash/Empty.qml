import QtQuick

// Nothing here yet: why, and what to do about it.
Column {
    id: root
    property string mood: "asleep"
    property string title: ""
    property string note: ""
    default property alias extra: slot.data
    spacing: 8
    Puff { anchors.horizontalCenter: parent.horizontalCenter; anchors.horizontalCenterOffset: -0.08 * size; size: 96; mode: root.mood; looks: false }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; text: root.title; kind: "heading"; horizontalAlignment: Text.AlignHCenter }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(root.width, 380); text: root.note; color: Theme.c.soft; horizontalAlignment: Text.AlignHCenter }
    Item { width: 1; height: 4 }
    Item { id: slot; anchors.horizontalCenter: parent.horizontalCenter; width: childrenRect.width; height: childrenRect.height }
}
