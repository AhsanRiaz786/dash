import QtQuick
import Dash

// Three people talk. What concerns the person comes out as a task, and gets ticked off.
Story {
    id: s
    one: "#3A1A10"; two: "#C8511F"; three: "#FFC9A3"
    path: [[0.05, 470, 292], [0.56, 420, 280], [0.70, 137, 179], [0.80, 137, 179], [0.92, 470, 292]]
    presses: [[0.72, 0.76]]
    lines: [[0, "Everybody talks"], [0.36, "Dash finds your task"], [0.76, "Done"]]
    heat: ease(0.3, 0.5) * (1 - ease(0.8, 0.95)) * 0.8
    readonly property real gather: ease(0.34, 0.48)
    Repeater {
        model: [{ x: 60, y: 92, w: 190, from: 0.06 }, { x: 270, y: 138, w: 200, from: 0.14 }, { x: 92, y: 190, w: 230, from: 0.22 }]
        Story.Slab {
            required property var modelData
            required property int index
            readonly property bool own: index === 2
            x: modelData.x + ((own ? 105 : 260) - modelData.x) * s.gather
            y: modelData.y + (152 - modelData.y) * s.gather
            width: modelData.w; height: 42; radius: 21
            scale: s.pop(modelData.from) * (1 - 0.5 * s.gather); opacity: 1 - s.ease(0.40, 0.48)
            Rectangle { x: 8; y: 8; width: 26; height: 26; radius: 13; color: ["#FFB48F", "#A9C8F5", s.kit.brand][index] }
            Rectangle { x: 46; y: 13; width: parent.width * 0.6; height: 6; radius: 3; color: own ? s.kit.warm : "#CFC4BC" }
            Rectangle { x: 46; y: 25; width: parent.width * 0.38; height: 6; radius: 3; color: "#E3DAD3" }
        }
    }
    Story.Slab {
        x: 105; y: 112; width: 310; height: 134; radius: 24
        scale: s.pop(0.45); visible: scale > 0
        Txt { x: 22; y: 16; text: "For you"; kind: "label"; color: s.kit.brand }
        Rectangle {
            x: 21; y: 56; width: 22; height: 22; radius: 8
            color: s.t > 0.74 ? s.kit.brand : "transparent"; border { width: s.t > 0.74 ? 0 : 2; color: s.kit.brand }
            Icon { anchors.centerIn: parent; name: "check"; size: 15; color: s.kit.overBrand; scale: s.pop(0.74) }
        }
        Txt { x: 56; y: 55; text: "Call the printer"; kind: "strong"; font.pixelSize: 17; font.strikeout: s.t > 0.76; color: "#1A1613"; opacity: s.t > 0.76 ? 0.55 : 1; wrapMode: Text.NoWrap }
        Txt { x: 56; y: 86; text: "0:18  “I will call them tomorrow.”"; font.pixelSize: 13; color: "#6B605A"; opacity: s.ease(0.52, 0.6); wrapMode: Text.NoWrap }
    }
}
