import QtQuick
import QtQuick.Effects
import Dash

// Press once. The line hears a question and opens into an answer.
Story {
    id: s
    one: "#0A2A30"; two: "#17708C"; three: "#4DB3B8"
    path: [[0.05, 60, 330], [0.18, 274, 266], [0.34, 274, 266], [0.52, 430, 290]]
    presses: [[0.21, 0.26]]
    lines: [[0, "Press once to listen"], [0.29, "Someone asks a question"], [0.56, "Your answer opens"]]
    heat: ease(0.26, 0.38) * (1 - ease(0.52, 0.66)) + 0.35 * ease(0.56, 0.66) * (1 - ease(0.78, 0.92))
    readonly property real open: s.t > 0.54 ? s.pop(0.54) : 0
    readonly property real talk: ease(0.28, 0.33) * (1 - ease(0.48, 0.55))
    Rectangle {
        id: card
        width: 200 + 170 * s.open; height: 62 + 112 * s.open
        x: (s.width - width) / 2; y: 104 - 14 * s.open
        radius: 31 - 5 * s.open
        color: "#F7FBFA"
        Row {
            x: 28.5; y: 20; height: 22
            Repeater {
                model: 13
                Item {
                    id: slot
                    required property int index
                    width: 11; height: 22
                    readonly property real far: Math.abs(index - 6)
                    readonly property real voice: s.talk * (1 - far / 8.5) * (0.5 + 0.5 * Math.sin(s.t * 6.4 * 9 + index * 1.9))
                    Rectangle {
                        anchors.centerIn: parent
                        width: s.t < 0.24 ? 11.5 : 5; height: 5 + 30 * slot.voice; radius: s.t < 0.24 ? 0.5 : 2.5
                        color: slot.far < 1.5 && slot.voice > 0.1 ? "#FF8A45" : "#0B5C63"
                        Behavior on width { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutBack } }
                    }
                }
            }
        }
        Column {
            x: 26; y: 62; spacing: 13; opacity: Math.min(1, s.open)
            Repeater { model: [318, 296, 306, 190]; Rectangle { required property int modelData; required property int index; width: modelData * s.ease(0.57 + index * 0.035, 0.66 + index * 0.035); height: 10; radius: 5; color: index === 0 ? "#0E1B1F" : "#8FA5A6" } }
        }
    }
    Rectangle {
        x: 260 - width / 2; y: 250 - height / 2; width: 64; height: 64; radius: 32
        color: "#FF9A5B"
        opacity: 1 - s.ease(0.46, 0.54)
        scale: s.held ? 0.88 : 1 + 0.05 * s.swing(0.26)
        Behavior on scale { NumberAnimation { duration: 110 } }
        Icon { anchors.centerIn: parent; name: s.t < 0.24 ? "play" : "square"; size: 26; weight: 2.4; fill: true; color: "#2B1204" }
    }
}
