import QtQuick
import Dash

// One meeting. Its notes make room for every word that was said, and that goes into a file.
Story {
    id: s
    one: "#311710"; two: "#C04B1E"; three: "#FFCBA8"
    path: [[0.05, 470, 292], [0.24, 470, 292], [0.33, 236, 141], [0.44, 236, 141], [0.62, 419, 105], [0.72, 419, 105], [0.88, 470, 292]]
    presses: [[0.35, 0.40], [0.64, 0.69]]
    lines: [[0, "Your tasks on one side"], [0.42, "Every word on the other"], [0.70, "Saved as a file"]]
    heat: 0.7 * ease(0.66, 0.74) * (1 - ease(0.84, 0.94))
    readonly property real side: t > 0.38 ? pop(0.38) : 0
    readonly property bool kept: t > 0.67
    Story.Slab {
        x: 75; y: 82; width: 370; height: 208; radius: 24
        Txt { x: 22; y: 14; text: "Spring campaign"; kind: "strong"; font.pixelSize: 18; color: "#1A1613"; wrapMode: Text.NoWrap }
        Rectangle {
            x: 326; y: 5; width: 36; height: 36; radius: 18; color: s.kept ? s.done : "#F3E9E3"
            scale: s.held && s.t > 0.6 ? 0.88 : 1 + 0.12 * s.swing(0.67)
            Behavior on scale { NumberAnimation { duration: 110 } }
            Icon { anchors.centerIn: parent; name: s.kept ? "check" : "download"; size: 18; color: s.kept ? "#FFFFFF" : "#6B4A3A" }
        }
        Rectangle {
            // The two sides of a meeting, with the chosen one filled.
            x: 20; y: 44; width: 206; height: 32; radius: 16; color: "#F3E9E3"
            Rectangle { x: 2 + 88 * s.side; y: 2; width: 88 + 26 * Math.min(1, s.side); height: 28; radius: 14; color: "#1A1613" }
            Txt { x: 2; width: 88; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignHCenter; text: "Notes"; kind: "strong"; font.pixelSize: 14; color: s.t > 0.38 ? "#6B4A3A" : "#FFFFFF" }
            Txt { x: 90; width: 114; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignHCenter; text: "Transcript"; kind: "strong"; font.pixelSize: 14; color: s.t > 0.38 ? "#FFFFFF" : "#6B4A3A" }
        }
        Item {
            x: 1; y: 86; width: 368; height: 112; clip: true
            Column {
                x: 21 - 368 * s.side; spacing: 10; topPadding: 4
                Repeater {
                    model: ["Call the printer", "Send Mia the new plan"]
                    Row {
                        id: task
                        required property string modelData
                        required property int index
                        readonly property real there: s.t > 0.1 + index * 0.06 ? s.pop(0.1 + index * 0.06) : 0
                        spacing: 12; opacity: Math.min(1, there * 1.4)
                        transform: Translate { y: 16 * (1 - task.there) }
                        Rectangle { width: 22; height: 22; radius: 8; color: "transparent"; border { width: 2; color: s.kit.brand } }
                        Txt { text: task.modelData; font.pixelSize: 17; color: "#1A1613"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                    }
                }
            }
            Column {
                x: 21 + 368 * (1 - s.side); spacing: 9; topPadding: 2
                Repeater {
                    model: [["0:31", "Can you send the plan by Friday?"], ["0:36", "Yes, I will."], ["0:48", "And I’ll call the printer."]]
                    Row {
                        id: said
                        required property var modelData
                        required property int index
                        spacing: 12; opacity: s.ease(0.40 + index * 0.03, 0.47 + index * 0.03)
                        Txt { width: 34; text: said.modelData[0]; font.pixelSize: 13; color: "#8A7C74"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                        Txt { text: said.modelData[1]; font.pixelSize: 16; color: "#1A1613"; wrapMode: Text.NoWrap }
                    }
                }
            }
        }
    }
}
