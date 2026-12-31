import QtQuick
import Dash

// The chosen tab stretches to its new place, and a menu springs out of its button.
Story {
    id: s
    one: "#1A1030"; two: "#7A2E4E"; three: "#FFB58C"
    path: [[0.05, 470, 292], [0.2, 340, 116], [0.3, 340, 116], [0.46, 146, 262], [0.56, 146, 262], [0.7, 262, 176], [0.84, 470, 292]]
    presses: [[0.22, 0.26], [0.48, 0.52]]
    lines: [[0, "Pick a tab"], [0.26, "It glides there"], [0.52, "Menus spring open"]]
    heat: ease(0.24, 0.36) * (1 - ease(0.8, 0.92))
    readonly property real cell: 106
    // The side it moves to goes first, the other one follows.
    readonly property real leads: pop(0.24)
    readonly property real follows: ease(0.25, 0.33)
    readonly property real menu: pop(0.5)
    Story.Slab {
        x: 95; y: 88; width: 330; height: 54; radius: 18
        Item {
            id: row
            x: 6; y: 6; width: s.cell * 3; height: 42
            component Names: Row {
                property color ink: "#1A1613"
                Repeater { model: ["Notes", "Transcript", "Answers"]; Txt { required property string modelData; width: s.cell; height: 42; text: modelData; kind: "strong"; font.pixelSize: 15; color: parent.ink; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; wrapMode: Text.NoWrap } }
            }
            Names {}
            Rectangle {
                readonly property real begins: 2 * s.cell * s.follows
                readonly property real ends: Math.min(3 * s.cell, s.cell + 2 * s.cell * s.leads)
                readonly property real thin: Math.min(3, Math.max(0, (ends - begins) / s.cell - 1) * 2)
                x: begins; y: thin; width: Math.max(s.cell * 0.8, ends - begins); height: 42 - 2 * thin; radius: 13; color: s.kit.brand; clip: true
                Names { x: -parent.x; y: -parent.y; ink: s.kit.overBrand }
            }
        }
    }
    Rectangle {
        x: 124; y: 240; width: 44; height: 44; radius: 22; color: "#FDFBFA"; scale: s.held && s.t > 0.4 ? 0.9 : 1
        Icon { anchors.centerIn: parent; name: "plus"; size: 20; color: "#1A1613"; rotation: 45 * Math.min(1.1, s.menu) }
    }
    Story.Slab {
        visible: s.menu > 0.01
        x: 182; y: 156; width: 214; height: 128; radius: 22
        transformOrigin: Item.BottomLeft; scale: 0.7 + 0.3 * s.menu; opacity: Math.min(1, s.menu * 1.6)
        Repeater {
            model: [["crop", "Part of the screen"], ["file-text", "Add documents"], ["list-checks", "Take meeting notes"]]
            Row {
                required property var modelData
                required property int index
                readonly property real here: s.pop(0.515 + index * 0.012)
                x: 20; y: 21 + index * 33 + 10 * (1 - here); spacing: 12; opacity: Math.min(1, here * 1.4)
                Icon { name: modelData[0]; size: 18; color: "#C23E0A"; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: modelData[1]; font.pixelSize: 15; color: "#1A1613"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
}
