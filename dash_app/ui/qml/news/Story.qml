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
    readonly property Look kit: Theme.c.bold ? Theme.c : Theme.day      // the colours of the buttons in the picture
    readonly property color over: Theme.c.bold ? kit.ink : "#FFFFFF"   // what is drawn straight on the background
    readonly property bool deep: Theme.c.bold && kit.field.hslLightness < 0.4
    readonly property color done: deep ? kit.field : kit.good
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

    Item {
        // In a bold theme: a light ground, with a sun that rises while something is being done.
        anchors.fill: parent; visible: Theme.c.bold
        Rectangle { anchors.fill: parent; color: root.deep ? Theme.c.here : Theme.c.moon }
        Rectangle { x: parent.width - width * 0.72; y: parent.height - height * (0.42 + 0.08 * root.heat); width: parent.width * 0.618; height: width; radius: width / 2; color: root.deep ? Theme.c.moon : Theme.c.glow }
        Rectangle { x: 60; y: 46; width: 20; height: 20; radius: 10; color: Theme.c.dot }
        Rectangle {
            // The wave that leaves the finger.
            readonly property real grown: root.last ? Math.min(1, (root.t - root.last[0]) * root.length / 1.1) : 0
            readonly property point from: root.last ? root.place(root.last[0]) : Qt.point(0, 0)
            visible: grown > 0 && grown < 1 && Theme.motion
            width: 60 + 380 * grown; height: width; radius: width / 2; x: from.x - width / 2; y: from.y - height / 2
            color: "transparent"; border { width: 10 * (1 - grown) + 1; color: Theme.c.dot } opacity: 0.5 * (1 - grown)
        }
    }
    ShaderEffect {
        anchors.fill: parent; visible: !Theme.c.bold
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
        NumberAnimation on time { running: root.live && Theme.motion && !Theme.c.bold; from: 0.13; to: 1.13; duration: 46000; loops: Animation.Infinite }
    }
    Item {
        id: stage
        anchors.fill: parent
        opacity: Theme.motion ? Math.min(root.again ? root.ramp(0, 0.045) : 1, 1 - root.ramp(0.95, 0.99)) : 1
        layer.enabled: opacity < 1
        layer.smooth: true
        layer.textureSize: root.layer.textureSize
    }
    // The finished picture fades before the scene starts again, so the loop has no jump.
    property bool again: false
    property real before: 0
    onTChanged: { if (t < before) again = before > 0.97; before = t }
    // The bubble that says what to do now.
    Item {
        id: bubble
        property string shown: root.words
        width: label.implicitWidth + 34; height: 38
        anchors.horizontalCenter: parent.horizontalCenter
        y: 24
        visible: shown !== ""
        Behavior on width { enabled: Theme.motion; Spring {} }
        Behavior on shown { enabled: Theme.motion; SequentialAnimation { NumberAnimation { target: label; property: "opacity"; to: 0; duration: 90 } PropertyAction {} PauseAnimation { duration: 130 } NumberAnimation { target: label; property: "opacity"; to: 1; duration: 150 } } }
        RectangularShadow { anchors.fill: parent; radius: 19; offset.y: 6; blur: 18; color: "#400D0A09" }
        Rectangle { anchors.fill: parent; radius: 19; color: "#FFFFFF" }
        Txt { id: label; anchors.centerIn: parent; text: bubble.shown; kind: "strong"; color: "#1A1613"; wrapMode: Text.NoWrap }
    }
    // A white card in the picture. On a light ground it needs a line and a shadow.
    component Slab: Rectangle {
        id: slab
        color: "#FDFBFA"
        border { width: Theme.c.bold ? 1 : 0; color: Theme.c.line }
        RectangularShadow { z: -1; anchors.fill: parent; radius: slab.radius; visible: Theme.c.bold; offset.y: 8; blur: 24; color: Theme.c.shade }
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
        Rectangle { anchors.fill: parent; radius: 15; color: "#B8FFFFFF"; border { width: 3; color: root.held ? Theme.c.bold ? root.kit.brand : root.warm : "#FFFFFF" } Behavior on border.color { ColorAnimation { duration: 120 } } }
    }
}
