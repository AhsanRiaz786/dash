import QtQuick
import Dash

// A call begins, the small tag offers to listen, and at the end the notes are there.
Story {
    id: s
    one: "#17110F"; two: "#A8481E"; three: "#FFC49C"
    path: [[0.1, 480, 300], [0.3, 384, 272], [0.42, 384, 272], [0.56, 480, 300]]
    presses: [[0.34, 0.38]]
    lines: [[0, "A call begins"], [0.2, "Dash offers to listen"], [0.62, "Your notes are there"]]
    heat: ease(0.36, 0.48) * (1 - ease(0.74, 0.88))
    readonly property real offered: t > 0.16 && t < 0.42 ? pop(0.16) : t >= 0.42 ? 1 - ease(0.42, 0.47) : 0
    readonly property real noted: pop(0.62)
    Story.Slab {
        // The call: two people, and the one who speaks has a bright edge.
        x: 100; y: 84; width: 320; height: 150; radius: 24
        opacity: 1 - 0.75 * s.ease(0.56, 0.64); scale: 1 - 0.06 * s.ease(0.56, 0.64)
        Repeater {
            model: ["#F6D9C8", "#E6DDF2"]
            Rectangle {
                required property string modelData
                required property int index
                readonly property bool speaks: Math.floor(s.t * 9) % 2 === index
                x: 16 + index * 148; y: 16; width: 140; height: 118; radius: 16; color: modelData
                border { width: 3; color: speaks ? s.kit.brand : "transparent" }
                Icon { anchors.centerIn: parent; name: "user-round"; size: 46; color: "#3A2A22" }
            }
        }
    }
    Rectangle {
        // The tag comes up from the edge.
        visible: s.offered > 0.01
        x: 260 - width / 2; y: 322 - 88 * s.offered; width: 292; height: 52; radius: 26; color: "#1B1614"
        Puff { x: 11; anchors.verticalCenter: parent.verticalCenter; size: 34; looks: false; mode: s.t > 0.34 ? "success" : "idle" }
        Txt { x: 54; anchors.verticalCenter: parent.verticalCenter; text: "Call started"; kind: "strong"; font.pixelSize: 15; color: "#FFFFFF"; wrapMode: Text.NoWrap }
        Rectangle {
            x: parent.width - width - 8; anchors.verticalCenter: parent.verticalCenter; width: 122; height: 36; radius: 18; color: s.kit.brand; scale: s.held ? 0.94 : 1
            Row { anchors.centerIn: parent; spacing: 8; Icon { name: "headphones"; size: 17; color: s.kit.overBrand; anchors.verticalCenter: parent.verticalCenter } Txt { text: "Listen"; kind: "strong"; color: s.kit.overBrand; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter } }
        }
    }
    Story.Slab {
        visible: s.t > 0.62
        x: 140; y: 92 + 40 * (1 - s.noted); width: 240; height: 176; radius: 26; opacity: Math.min(1, s.noted * 1.5)
        Txt { x: 20; y: 18; text: "Monday call"; kind: "strong"; font.pixelSize: 16; color: "#1A1613"; wrapMode: Text.NoWrap }
        Repeater {
            model: ["Budget stays the same", "Call the printer", "Mia sends the plan"]
            Row {
                required property string modelData
                required property int index
                x: 20; y: 56 + index * 36; spacing: 10; opacity: Math.min(1, s.pop(0.67 + index * 0.04) * 1.5)
                Icon { name: "check"; size: 17; color: "#C23E0A"; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: modelData; font.pixelSize: 15; color: "#1A1613"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
}
