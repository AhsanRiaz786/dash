import QtQuick

// A drawing of a screen: a call, and the answer window that opens above it.
Rectangle {
    id: root
    readonly property color ink: Theme.c.heroInk
    radius: 20
    color: Theme.c.hero
    border { width: 1; color: Theme.c.heroLine }
    clip: true
    Accessible.role: Accessible.Graphic
    Accessible.name: "The answer window at the edge of a screen, above a video call"
    Row {
        x: 22; y: 22; spacing: 10
        Repeater {
            model: 2
            Rectangle {
                required property int index
                width: (root.width - 54) / 2; height: root.height - 44; radius: 13; color: Qt.tint(root.color, Qt.alpha(root.ink, 0.06))
                Rectangle { width: 34; height: 34; radius: 17; color: Qt.tint(root.color, Qt.alpha(root.ink, 0.16)); x: 18; anchors.verticalCenter: parent.verticalCenter; visible: parent.index === 0 }
                Row { visible: parent.index === 0; x: 64; anchors.verticalCenter: parent.verticalCenter; spacing: 4; Repeater { model: [8, 15, 22, 13, 18, 9]; Rectangle { required property int modelData; width: 4; height: modelData; radius: 2; color: Qt.tint(root.color, Qt.alpha(root.ink, 0.42)); anchors.verticalCenter: parent.verticalCenter } } }
            }
        }
    }
    Item {
        id: card
        width: Math.min(270, root.width * 0.48); height: root.height - 40
        x: root.width - width - 30; y: 20
        property real shown: Theme.motion ? 0 : 1
        opacity: shown; scale: 0.92 + 0.08 * shown; transformOrigin: Item.TopRight
        NumberAnimation on shown { running: Theme.motion; from: 0; to: 1; duration: 520; easing.type: Easing.OutBack }
        Lifted { anchors.fill: parent; radius: 14; pal: Theme.card }
        Column {
            x: 16; y: root.height < 140 ? 12 : 15; width: parent.width - 32; spacing: root.height < 140 ? 6 : 9
            Row { spacing: 8; Rectangle { width: 14; height: 3; radius: 1.5; color: "#FF6A2B"; anchors.verticalCenter: parent.verticalCenter } Txt { text: "Why do we have leap years?"; pal: Theme.card; kind: "small"; font.pixelSize: 12; wrapMode: Text.NoWrap } }
            Txt { width: parent.width; pal: Theme.card; font.pixelSize: 13; text: "Six extra hours a year add up to one more day every four years."; maximumLineCount: root.height < 140 ? 2 : 4; elide: Text.ElideRight }
        }
    }
}
