import QtQuick
import Dash

// A question goes up, and the answer comes with the meeting it was found in.
Story {
    id: s
    one: "#2B140C"; two: "#B0451A"; three: "#FFC4A0"
    path: [[0.05, 470, 292], [0.24, 470, 292], [0.32, 421, 268], [0.42, 421, 268], [0.58, 470, 292]]
    presses: [[0.34, 0.39]]
    lines: [[0, "Ask in your own words"], [0.42, "Dash looks in your notes"], [0.60, "And says which meeting"]]
    heat: ease(0.36, 0.46) * (1 - ease(0.56, 0.66))
    readonly property string question: "What did I promise Mia?"
    readonly property bool sent: t > 0.37
    readonly property real up: sent ? pop(0.37) : 0
    readonly property real found: t > 0.54 ? pop(0.54) : 0
    Rectangle {
        // The question, once it is sent.
        width: asked.implicitWidth + 36; height: 44; radius: 22
        x: 445 - width; y: 84 + 60 * (1 - s.up); color: s.kit.brand
        opacity: Math.min(1, s.up * 1.5); visible: opacity > 0
        Txt { id: asked; anchors.centerIn: parent; text: s.question; kind: "strong"; font.pixelSize: 16; color: s.kit.overBrand; wrapMode: Text.NoWrap }
    }
    Row {
        // Thinking.
        x: 92; y: 156; spacing: 7
        opacity: s.ease(0.42, 0.46) * (1 - s.ease(0.52, 0.55)); visible: opacity > 0
        Repeater { model: 3; Rectangle { required property int index; width: 9; height: 9; radius: 4.5; color: s.over; y: -6 * Math.max(0, Math.sin(s.t * 90 - index * 0.9)) } }
    }
    Story.Slab {
        x: 75; y: 138 + 22 * (1 - s.found); width: 300; height: 92; radius: 22
        opacity: Math.min(1, s.found * 1.4); visible: opacity > 0
        Txt { x: 20; y: 15; text: "The new plan, by Friday."; kind: "strong"; font.pixelSize: 18; color: "#1A1613"; wrapMode: Text.NoWrap }
        Rectangle {
            readonly property real there: s.t > 0.62 ? s.pop(0.62) : 0
            x: 18; y: 50; width: source.implicitWidth + 24; height: 28; radius: 14; color: "#F3E9E3"
            scale: 0.7 + 0.3 * there; opacity: Math.min(1, there * 1.4); transformOrigin: Item.Left
            Row {
                id: source
                anchors.centerIn: parent; spacing: 6
                Icon { name: "file-text"; size: 14; color: "#6B4A3A"; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: "Spring campaign, Tuesday"; font.pixelSize: 13; color: "#6B4A3A"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
    Story.Slab {
        x: 75; y: 244; width: 370; height: 48; radius: 24
        Txt {
            x: 22; anchors.verticalCenter: parent.verticalCenter; font.pixelSize: 16; wrapMode: Text.NoWrap
            text: s.sent ? "Ask anything" : s.question.slice(0, Math.round(s.question.length * s.ramp(0.08, 0.28))) || "Ask anything"
            color: s.sent || s.t <= 0.085 ? "#8A7C74" : "#1A1613"
        }
        Rectangle {
            x: 326; y: 6; width: 36; height: 36; radius: 18; color: s.kit.brand
            scale: s.held ? 0.88 : 1
            Behavior on scale { NumberAnimation { duration: 110 } }
            Icon { anchors.centerIn: parent; name: "corner-down-left"; size: 18; color: s.kit.overBrand }
        }
    }
}
