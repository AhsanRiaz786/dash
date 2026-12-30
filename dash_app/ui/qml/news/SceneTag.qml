import QtQuick
import Dash

// The tag is picked up and let go. It falls to the edge, bounces, and opens.
Story {
    id: s
    one: "#3A1A10"; two: "#D05A24"; three: "#FFD2B0"
    path: [[0.05, 96, 292], [0.16, 150, 262], [0.20, 150, 262], [0.40, 330, 128], [0.46, 330, 128], [0.58, 470, 170], [0.70, 331, 262], [0.76, 331, 262], [0.88, 452, 294]]
    presses: [[0.18, 0.44]]
    lines: [[0, "Pick up the tag"], [0.46, "Let it go"], [0.68, "It is there when you need it"]]
    heat: 0.7 * ease(0.2, 0.4) * (1 - ease(0.5, 0.75))
    readonly property real rest: 262
    // Falls, and comes back up twice, each time less.
    readonly property var drop: {
        const now = (s.t - 0.44) * s.length
        if (now <= 0) return [0, 0]
        const parts = [[0.36, 1], [0.38, 0.3], [0.22, 0.09]]
        let left = now
        for (let i = 0; i < parts.length; i++) {
            const long = parts[i][0], high = parts[i][1]
            if (left < long) { const p = left / long; return [i ? 1 - high * 4 * p * (1 - p) : p * p, i ? Math.max(0, 1 - left / 0.09) * high * 1.6 : 0] }
            left -= long
        }
        return [1, 0]
    }
    readonly property bool falls: s.t >= 0.44
    readonly property real open: s.t > 0.70 ? s.pop(0.70) : 0
    Rectangle {
        // A screen with a window on it.
        x: 60; y: 80; width: 400; height: 206; radius: 20
        color: Qt.alpha("#FDFBFA", 0.94); border { width: Theme.c.bold ? 1 : 0; color: Theme.c.line }
        Rectangle { x: 26; y: 24; width: 180; height: 108; radius: 14; color: "#F3ECE7"; Column { x: 16; y: 18; spacing: 11; Repeater { model: [96, 140, 124, 84]; Rectangle { required property int modelData; required property int index; width: modelData; height: 8; radius: 4; color: index ? "#D9CDC5" : "#8E7F76" } } } }
        Rectangle { x: 226; y: 24; width: 148; height: 108; radius: 14; color: "#FBE3D4" }
    }
    Rectangle {
        id: tag
        readonly property real cx: s.t < 0.18 ? 150 : s.falls ? 330 : s.finger.x
        readonly property real cy: s.t < 0.18 ? s.rest : s.falls ? 128 + (s.rest - 128) * s.drop[0] : s.finger.y
        width: 58 + 78 * s.open; height: 40; radius: 20
        x: cx - width / 2; y: cy - height / 2
        color: "#1C1512"; border { width: 1; color: "#3A2C25" }
        transform: Scale { origin.x: tag.width / 2; origin.y: tag.height; xScale: 1 + s.drop[1] * 0.35; yScale: 1 - s.drop[1] * 0.45 }
        Mark { x: 16 - 2 * s.open; anchors.verticalCenter: parent.verticalCenter; size: 26 }
        Icon { x: 60; anchors.verticalCenter: parent.verticalCenter; name: "mic"; size: 19; color: "#FFFFFF"; opacity: Math.max(0, s.open * 2 - 1); visible: opacity > 0 }
        Icon { x: 98; anchors.verticalCenter: parent.verticalCenter; name: "headphones"; size: 19; color: "#FFFFFF"; opacity: Math.max(0, s.open * 2 - 1); visible: opacity > 0 }
    }
}
