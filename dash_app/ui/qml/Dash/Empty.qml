import QtQuick

// Nothing here yet: why, and what to do about it.
Column {
    id: root
    property string mood: "asleep"
    property string title: ""
    property string note: ""
    default property alias extra: slot.data
    spacing: 8
    Item {
        // In a bold theme the puff sits on a sun that rises from the bottom of the page.
        parent: root.parent; anchors.fill: parent; clip: true; z: -1
        visible: Theme.c.bold; opacity: root.opacity
        Sun { width: Math.max(480, parent.width * 0.618); x: (parent.width - width) / 2; y: root.y + 52; color: Theme.c.glow }
        Bauble { x: parent.width * 0.7; reach: Math.max(40, root.y + 8); size: 26 }
    }
    Item {
        // What people say floats past while it waits.
        width: Math.min(root.width, 460); height: 132
        anchors.horizontalCenter: parent.horizontalCenter
        Crowd { anchors.fill: parent; places: [{ x: 0.12, y: 0.62, size: 74, near: 0.9 }, { x: 0.27, y: 0.12, size: 44, near: 0.4 }, { x: 0.88, y: 0.5, size: 82, near: 1 }, { x: 0.72, y: 0.06, size: 40, near: 0.35 }] }
        Puff { anchors.centerIn: parent; anchors.horizontalCenterOffset: -0.08 * size; size: 104; mode: root.mood; looks: false }
    }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; text: root.title; kind: "heading"; horizontalAlignment: Text.AlignHCenter }
    Txt { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(root.width, 380); text: root.note; color: Theme.c.soft; horizontalAlignment: Text.AlignHCenter }
    Item { width: 1; height: 4 }
    Item { id: slot; anchors.horizontalCenter: parent.horizontalCenter; width: childrenRect.width; height: childrenRect.height }
}
