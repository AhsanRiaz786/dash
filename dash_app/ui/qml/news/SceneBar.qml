import QtQuick
import QtQuick.Effects
import Dash

// The large window folds into one line. A question goes in, and the answer opens above it.
Story {
    id: s
    one: "#1C1210"; two: "#A8431B"; three: "#FFC09A"
    path: [[0.05, 430, 270], [0.16, 393, 104], [0.24, 393, 104], [0.40, 470, 292], [0.52, 432, 256], [0.60, 432, 256], [0.74, 480, 296]]
    presses: [[0.19, 0.23], [0.55, 0.58]]
    lines: [[0, "One press"], [0.27, "Dash becomes a bar"], [0.62, "The answer opens above it"]]
    heat: ease(0.2, 0.32) * (1 - ease(0.6, 0.74))
    readonly property real small: t > 0.22 ? pop(0.22) : 0
    readonly property bool sent: t > 0.56
    readonly property real up: sent ? pop(0.62) : 0
    readonly property string question: "Who sends the plan?"
    Story.Slab {
        // The large window, on its way to the bar.
        width: 330 - 40 * Math.min(1, s.small); height: 200 - 140 * Math.min(1, s.small); radius: 22
        x: 95; y: 80 + 130 * Math.min(1, s.small)
        opacity: 1 - Math.min(1, s.small * 2.2); visible: opacity > 0
        Rectangle { x: 0; width: 84; height: parent.height; topLeftRadius: 22; bottomLeftRadius: 22; color: "#F1E8E3" }
        Mark { x: 14; y: 14; size: 24 }
        Repeater { model: 4; Rectangle { required property int index; x: 16; y: 56 + index * 26; width: 50; height: 9; radius: 4.5; color: index ? "#DDD0C8" : "#1A1613" } }
        Repeater { model: 3; Rectangle { required property int index; x: 108; y: 70 + index * 24; width: [190, 160, 110][index]; height: 11; radius: 5.5; color: "#E7DDD7" } }
        Icon { x: 288; y: 14; name: "window-small"; size: 20; color: "#6B4A3A" }
    }
    Rectangle {
        // The answer.
        x: 75; width: 370; height: 82; radius: 22; y: 116 + 20 * (1 - s.up)
        color: "#F21A1310"; border { width: 1; color: "#4A3A33" }
        opacity: Math.min(1, s.up * 1.5); visible: opacity > 0
        Txt { x: 20; y: 14; text: s.question; font.pixelSize: 13; color: "#FF9A6B"; wrapMode: Text.NoWrap }
        Txt { x: 20; y: 38; text: "Mia does, by Friday."; kind: "strong"; font.pixelSize: 18; color: "#FFF6F0"; wrapMode: Text.NoWrap }
    }
    Item {
        id: bar
        x: 75; y: 210; width: 370; height: 74
        opacity: Math.min(1, s.small * 1.4); visible: opacity > 0
        scale: 0.8 + 0.2 * s.small
        RectangularShadow { anchors.fill: parent; radius: 24; offset.y: 10; blur: 26; color: "#660D0A09" }
        Rectangle { anchors.fill: parent; radius: 24; color: "#F21A1310"; border { width: 1; color: "#4A3A33" } }
        Rectangle { x: -14; y: 9; width: 30; height: 30; radius: 10; color: "#1A1310"; border { width: 1; color: "#4A3A33" } Mark { anchors.centerIn: parent; size: 21 } }
        Txt {
            x: 26; y: 13; font.pixelSize: 15; wrapMode: Text.NoWrap
            text: s.sent ? "Ask anything" : s.question.slice(0, Math.round(s.question.length * s.ramp(0.36, 0.51))) || "Ask anything"
            color: s.sent || s.t < 0.365 ? "#93857D" : "#FFF6F0"
        }
        Row {
            x: 18; y: 45; spacing: 14
            Icon { name: "plus"; size: 15; color: "#C9BBB3" }
            Icon { name: "folder"; size: 15; color: "#FF8A57" }
            Icon { name: "crop"; size: 15; color: "#C9BBB3" }
        }
        Rectangle {
            x: 341; y: 30; width: 32; height: 32; radius: 16; anchors.right: parent.right; anchors.rightMargin: 9; color: s.kit.brand
            scale: s.t > 0.5 && s.held ? 0.88 : 1
            Behavior on scale { NumberAnimation { duration: 110 } }
            Icon { anchors.centerIn: parent; name: "chevron-right"; size: 18; color: s.kit.overBrand }
        }
    }
}
