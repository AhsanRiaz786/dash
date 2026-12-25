import QtQuick
import QtQuick.Effects
import Dash

// One card's moving picture. Everything follows `t`, from 0 to 1 over 6.4 seconds,
// so any moment can be shown on its own and the loop has no visible seam.
Item {
    id: root
    default property alias inside: stage.data
    property real t: 0
    property bool live: false
    readonly property real length: 6.4
    property color one: "#24140E"
    property color two: "#C24A1B"
    property color three: "#FFB58C"
    property color warm: "#FF8A45"
    property var path: []                // [[t, x, y], ...] where the finger goes
    property var presses: []             // [[down, up], ...]
    property var lines: []               // [[t, words], ...] what the bubble says
    property real heat: 0
    readonly property point finger: place(t)
    readonly property bool held: presses.some(p => t >= p[0] && t < p[1])
    readonly property var last: [...presses].reverse().find(p => t >= p[0]) ?? null
    readonly property string words: ([...lines].reverse().find(l => t >= l[0]) ?? [0, ""])[1]

    function ramp(a, b) { return Math.max(0, Math.min(1, (t - a) / (b - a))) }
    function ease(a, b) { const x = ramp(a, b); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }
    // A spring let go at moment `a`: overshoots a little, then rests at 1.
    function pop(a) { const s = (t - a) * length; return s <= 0 ? 0 : 1 - Math.exp(-8 * s) * Math.cos(13 * s) }
    // A push that swings back to 0 after moment `a`.
    function swing(a) { const s = (t - a) * length; return s <= 0 ? 0 : Math.exp(-4.2 * s) * Math.cos(11 * s) }
    function place(now) {
        if (!path.length) return Qt.point(0, 0)
        let from = path[0], to = path[path.length - 1]
        for (let i = 1; i < path.length; i++) if (now < path[i][0]) { from = path[i - 1]; to = path[i]; break } else from = to = path[i]
        const x = to[0] === from[0] ? 1 : Math.max(0, Math.min(1, (now - from[0]) / (to[0] - from[0])))
        const e = x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2
        return Qt.point(from[1] + (to[1] - from[1]) * e, from[2] + (to[2] - from[2]) * e)
    }

    width: 520; height: 320
    Accessible.ignored: true
    layer.enabled: true
    layer.smooth: true
    // Drawn at the size it is shown, so the round corners stay smooth on a large window.
    layer.textureSize: Qt.size(width * sharp, height * sharp)
    readonly property real sharp: Screen.devicePixelRatio * 1.5
    layer.effect: MultiEffect { maskEnabled: true; maskSource: shape; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
    Item { id: shape; anchors.fill: parent; layer.enabled: true; layer.smooth: true; layer.textureSize: root.layer.textureSize; visible: false; Rectangle { anchors.fill: parent; radius: 32; color: "black" } }

    ShaderEffect {
        anchors.fill: parent
        property real time: 0.13
        property real heat: root.heat
        property real ratio: width / height
        property real ripple: root.last ? Math.min(1, (root.t - root.last[0]) * root.length / 1.5) : 0
        property vector2d touch: { const p = root.last ? root.place(root.last[0]) : Qt.point(0, 0); return Qt.vector2d(p.x / root.width, p.y / root.height) }
        property color one: root.one
        property color two: root.two
        property color three: root.three
        property color warm: root.warm
        fragmentShader: "shaders/flow.frag.qsb"
        NumberAnimation on time { running: root.live && Theme.motion; from: 0.13; to: 1.13; duration: 46000; loops: Animation.Infinite }
    }
    Item {
        id: stage
        anchors.fill: parent
    }
    // The finished picture stays and melts into the first one, so the loop shows no seam.
    property real before: 0
    onTChanged: { if (before < 0.985 && t >= 0.985) ending.scheduleUpdate(); if (t < before) ending.kept = before > 0.98; before = t }
    ShaderEffectSource {
        id: ending
        property bool kept: false
        anchors.fill: parent
        sourceItem: stage; live: false; recursive: false; textureSize: root.layer.textureSize
        visible: kept && opacity > 0
        opacity: 1 - root.ramp(0, 0.055)
    }
    // The bubble that says what to do now.
    Item {
        id: bubble
        property string shown: root.words
        width: label.implicitWidth + 34; height: 38
        anchors.horizontalCenter: parent.horizontalCenter
        y: 24
        visible: shown !== ""
        Behavior on width { enabled: Theme.motion; SpringAnimation { spring: 5; damping: 0.42; mass: 0.7 } }
        Behavior on shown { enabled: Theme.motion; SequentialAnimation { NumberAnimation { target: label; property: "opacity"; to: 0; duration: 110 } PropertyAction {} NumberAnimation { target: label; property: "opacity"; to: 1; duration: 170 } } }
        RectangularShadow { anchors.fill: parent; radius: 19; offset.y: 6; blur: 18; color: "#400D0A09" }
        Rectangle { anchors.fill: parent; radius: 19; color: "#FFFFFF" }
        Txt { id: label; anchors.centerIn: parent; text: bubble.shown; kind: "strong"; color: "#1A1613"; wrapMode: Text.NoWrap }
    }
    // The finger.
    Item {
        visible: root.path.length > 0 && Theme.motion
        x: root.finger.x - 15; y: root.finger.y - 15
        width: 30; height: 30
        opacity: Math.min(root.ramp(0.03, 0.08), 1 - root.ramp(0.93, 0.97))
        scale: root.held ? 0.78 : 1
        Behavior on scale { NumberAnimation { duration: root.held ? 110 : 320; easing.type: root.held ? Easing.OutQuad : Easing.OutBack } }
        RectangularShadow { anchors.fill: parent; radius: 15; offset.y: 4; blur: 14; color: "#660D0A09" }
        Rectangle { anchors.fill: parent; radius: 15; color: "#B8FFFFFF"; border { width: 3; color: root.held ? root.warm : "#FFFFFF" } Behavior on border.color { ColorAnimation { duration: 120 } } }
    }
}
