import QtQuick
import Dash

// The menu gets room to breathe, and every icon draws itself again as one thin line.
Story {
    id: s
    one: "#1E120E"; two: "#B54A1C"; three: "#FFC6A4"
    path: [[0.05, 470, 292], [0.17, 178, 176], [0.26, 178, 176], [0.44, 470, 292]]
    presses: [[0.20, 0.24]]
    lines: [[0, "A new font"], [0.27, "More air"], [0.42, "New icons"]]
    heat: ease(0.22, 0.34) * (1 - ease(0.7, 0.84))
    readonly property real calm: t > 0.22 ? pop(0.22) : 0
    readonly property var menu: [["message-circle", "Chat"], ["users", "Meetings"], ["mic", "Practice"], ["folder", "Notes"]]
    readonly property var all: ["clock", "crop", "messages-square", "keyboard", "volume-2", "lock", "star", "pencil", "search"]
    Story.Slab {
        x: 75; y: 82; width: 188; height: 212; radius: 26
        Repeater {
            model: s.menu
            Item {
                required property var modelData
                required property int index
                x: 14; width: 160; height: 32 + 8 * s.calm
                y: 40 + index * 30 - (24 - index * 16) * s.calm
                Rectangle { anchors.fill: parent; radius: height * 0.36; color: "#F3E9E3"; opacity: index === 1 ? 1 : 0 }
                Icon { x: 11; name: parent.modelData[0]; size: 18; color: parent.index === 1 ? "#C23E0A" : "#4A3A33"; anchors.verticalCenter: parent.verticalCenter }
                Txt { x: 40; text: parent.modelData[1]; font.pixelSize: 15; font.letterSpacing: -0.9 * (1 - Math.min(1, s.calm)); color: "#1A1613"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
    Story.Slab {
        x: 277; y: 82; width: 168; height: 212; radius: 26
        Repeater {
            model: s.all
            Rectangle {
                required property string modelData
                required property int index
                readonly property real here: s.pop(0.33 + index * 0.02)
                x: 15 + index % 3 * 48; y: 37 + Math.floor(index / 3) * 48; width: 42; height: 42; radius: 14
                color: index === 4 ? s.kit.brand : "#F3E9E3"
                scale: 0.5 + 0.5 * here; opacity: Math.min(1, here * 1.6)
                Icon { anchors.centerIn: parent; name: parent.modelData; size: 21; color: parent.index === 4 ? s.kit.overBrand : "#1A1613" }
            }
        }
    }
}
