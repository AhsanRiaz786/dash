import QtQuick
import Dash

// The answer window turns back to what it said before.
Story {
    id: s
    one: "#1F120D"; two: "#9C3E18"; three: "#FFB995"
    path: [[0.05, 470, 292], [0.22, 300, 180], [0.30, 300, 160], [0.46, 300, 250], [0.56, 300, 250], [0.74, 470, 292]]
    presses: [[0.29, 0.47]]
    lines: [[0, "Missed an answer?"], [0.28, "Scroll up"], [0.52, "It is still there"]]
    heat: 0.6 * ease(0.3, 0.44) * (1 - ease(0.6, 0.74))
    readonly property real back: ease(0.30, 0.47)
    Rectangle {
        x: 110; y: 80; width: 300; height: 206; radius: 24
        color: "#1A1310"; border { width: 1; color: "#40302A" }
        Item {
            x: 1; y: 10; width: 298; height: 186; clip: true
            Column {
                y: -162 * (1 - s.back); spacing: 14
                Repeater {
                    model: [["When is the launch?", "On 9 February. The texts need one more week."], ["Who sends the plan?", "Mia does, by Friday."]]
                    Column {
                        id: one
                        required property var modelData
                        required property int index
                        x: 21; width: 250; height: index ? 170 : 148; spacing: 8; topPadding: 8
                        Txt { width: parent.width; text: one.modelData[0]; font.pixelSize: 14; color: "#FF9A6B" }
                        Txt { width: parent.width; text: one.modelData[1]; font.pixelSize: 19; color: "#FFF6F0" }
                    }
                }
            }
        }
        Rectangle { x: 289; y: 96 - 74 * s.back + 6; width: 5; height: 82; radius: 2.5; color: "#FFFFFF"; opacity: 0.25 + 0.45 * s.heat }
    }
}
