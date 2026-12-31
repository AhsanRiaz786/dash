import QtQuick
import Dash

// One button for every AI: the list opens, another one takes over, and the chat goes on.
Story {
    id: s
    one: "#23130D"; two: "#8E3A1A"; three: "#FFCBA8"
    path: [[0.05, 470, 292], [0.18, 424, 284], [0.26, 424, 284], [0.44, 392, 178], [0.54, 392, 178], [0.72, 470, 292]]
    presses: [[0.21, 0.25], [0.48, 0.52]]
    lines: [[0, "Nine AI services"], [0.27, "One button"], [0.55, "The chat goes on"]]
    heat: ease(0.22, 0.34) * (1 - ease(0.52, 0.66))
    readonly property bool turned: t > 0.5
    readonly property real opened: t > 0.23 ? pop(0.23) * (1 - ease(0.53, 0.58)) : 0
    readonly property var all: [["groq", "Groq"], ["openai", "OpenAI"], ["claude", "Claude"], ["deepseek", "DeepSeek"]]
    Story.Slab {
        x: 75; y: 246; width: 370; height: 48; radius: 24
        Txt { x: 22; anchors.verticalCenter: parent.verticalCenter; text: "Ask anything"; font.pixelSize: 16; color: "#8A7C74"; wrapMode: Text.NoWrap }
        Rectangle {
            id: button
            readonly property var now: s.turned ? s.all[2] : s.all[0]
            anchors { right: parent.right; rightMargin: 7; verticalCenter: parent.verticalCenter }
            width: 118; height: 34; radius: 17; color: "#F3E9E3"
            scale: s.held && s.t < 0.3 ? 0.94 : 1
            Behavior on scale { NumberAnimation { duration: 110 } }
            Row {
                anchors.centerIn: parent; spacing: 7
                Image { width: 17; height: 17; sourceSize: Qt.size(51, 51); source: "../Dash/makers/" + button.now[0] + ".svg"; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: button.now[1]; kind: "strong"; font.pixelSize: 14; color: "#1A1613"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
    Story.Slab {
        x: 235; y: 74; width: 210; height: 160; radius: 20
        transformOrigin: Item.BottomRight; scale: 0.7 + 0.3 * s.opened
        opacity: Math.min(1, s.opened * 1.5); visible: opacity > 0.01
        Rectangle {
            // The light on the row under the finger.
            x: 7; width: 196; height: 36; radius: 13; color: "#F3E9E3"
            y: 8 + 36 * 2 * s.ease(0.32, 0.45)
        }
        Repeater {
            model: s.all
            Item {
                id: row
                required property var modelData
                required property int index
                x: 7; y: 8 + index * 36; width: 196; height: 36
                Image { x: 12; width: 18; height: 18; sourceSize: Qt.size(54, 54); source: "../Dash/makers/" + row.modelData[0] + ".svg"; anchors.verticalCenter: parent.verticalCenter }
                Txt { x: 40; text: row.modelData[1]; kind: "strong"; font.pixelSize: 15; color: "#1A1613"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                Icon { visible: row.index === (s.turned ? 2 : 0); anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } name: "check"; size: 16; color: "#C23E0A" }
            }
        }
    }
}
