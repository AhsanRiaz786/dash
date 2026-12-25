import QtQuick
import Dash

// Hold a conversation with yourself: record, stop, and see what worked.
Story {
    id: s
    one: "#9A430C"; two: "#E0751F"; three: "#FFD6A6"
    path: [[0.05, 70, 282], [0.18, 275, 253], [0.25, 275, 253], [0.32, 330, 290], [0.44, 330, 290], [0.51, 275, 253], [0.58, 275, 253], [0.72, 460, 284]]
    presses: [[0.20, 0.25], [0.52, 0.56]]
    lines: [[0, "Press to answer out loud"], [0.27, "Say it your way"], [0.50, "Press again to stop"], [0.62, "See what worked"]]
    heat: ease(0.24, 0.36) * (1 - ease(0.54, 0.7))
    readonly property bool on: t >= 0.24 && t < 0.55
    readonly property int count: Math.floor(Math.max(0, Math.min(1, (t - 0.24) / 0.31)) * 24)
    Puff { x: 372; y: 20 + 46 * (1 - s.pop(0.02)); size: 88; looks: false; rim: Theme.c.bold; mode: s.t < 0.24 ? "idle" : s.on ? "listening" : s.t < 0.62 ? "thinking" : "success" }
    Rectangle {
        x: 80; y: 86; width: 360; height: 104; radius: 26; color: "#FDFBFA"
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; y: 32; height: 40
            opacity: 1 - s.ease(0.56, 0.62)
            Repeater {
                model: 25
                Item {
                    id: slot
                    required property int index
                    width: 12; height: 40
                    readonly property real far: Math.abs(index - 12)
                    readonly property real voice: (s.on ? 1 : 0) * s.ease(0.25, 0.3) * (1 - far / 16) * (0.35 + 0.65 * Math.abs(Math.sin(s.t * 6.4 * 5 + index * 1.3) * Math.sin(s.t * 6.4 * 2.1 + index * 0.4)))
                    Rectangle {
                        anchors.centerIn: parent
                        width: s.t < 0.24 ? 12.5 : 5; height: 5 + 44 * slot.voice; radius: s.t < 0.24 ? 0.5 : 2.5
                        color: slot.far < 2.5 && slot.voice > 0.1 ? s.kit.warm : s.kit.brand
                        Behavior on height { NumberAnimation { duration: Theme.ms(90) } }
                        Behavior on width { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutBack } }
                    }
                }
            }
        }
        Column {
            x: 26; anchors.verticalCenter: parent.verticalCenter; spacing: 13
            Repeater {
                model: [[s.kit.good, 214], [s.kit.warm, 176], [s.kit.brand, 240]]
                Row {
                    id: line
                    required property var modelData
                    required property int index
                    readonly property real here: s.pop(0.61 + index * 0.04)
                    spacing: 12; opacity: Math.min(1, here); scale: 0.7 + 0.3 * here; transformOrigin: Item.Left
                    Rectangle { width: 16; height: 16; radius: 8; color: line.modelData[0] }
                    Rectangle { width: line.modelData[1] * s.ease(0.62 + line.index * 0.04, 0.72 + line.index * 0.04); height: 10; radius: 5; color: "#BDB3AD"; anchors.verticalCenter: parent.verticalCenter }
                }
            }
        }
    }
    Rectangle {
        x: 260 - width / 2; y: 236 - height / 2; width: 68; height: 68; radius: 34; color: s.kit.warm
        scale: s.held ? 0.88 : 1 + 0.05 * s.swing(s.t < 0.5 ? 0.25 : 0.56)
        opacity: 1 - s.ease(0.6, 0.68)
        Behavior on scale { NumberAnimation { duration: 110 } }
        Icon { anchors.centerIn: parent; name: s.on ? "square" : "mic"; fill: s.on; size: 28; color: "#2B1204" }
    }
    Rectangle {
        x: 312; y: 220; width: 66; height: 32; radius: 16; color: Qt.alpha(s.over, 0.2)
        opacity: s.ease(0.25, 0.29) * (1 - s.ease(0.56, 0.6))
        Txt { anchors.centerIn: parent; text: "0:" + String(s.count).padStart(2, "0"); kind: "strong"; color: s.over; wrapMode: Text.NoWrap; font.features: { "tnum": 1 } }
    }
}
