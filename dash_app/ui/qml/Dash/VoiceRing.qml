import QtQuick
import "voice.mjs" as Follow

// The centre of a page that listens: six rings of light that bend with a voice and turn while Dash works.
ShaderEffect {
    id: root
    property string mode: "idle"      // idle, listening, speaking, processing
    property real level: 0
    property real side: 220
    property real dark: Theme.c.hero.hslLightness < 0.6 ? 1 : 0
    property real grain: Screen.devicePixelRatio
    property vector4d n0; property vector4d n1; property vector4d n2; property vector4d n3; property vector4d n4; property vector4d n5
    property vector4d waves; property vector4d bend; property vector4d light; property vector4d spot
    property vector2d shift
    property real radius: 0
    property real line: 1
    property var rings: null
    property real late: 0
    readonly property bool on: mode !== "idle"
    width: side; height: side
    blending: true
    Accessible.ignored: true
    fragmentShader: Qt.resolvedUrl("shaders/ring.frag.qsb")

    function four(a) { return Qt.vector4d(a[0], a[1], a[2], a[3] ?? 0) }
    function show() {
        const f = rings.frame(side / 2)
        n0 = four(f.normals[0]); n1 = four(f.normals[1]); n2 = four(f.normals[2]); n3 = four(f.normals[3]); n4 = four(f.normals[4]); n5 = four(f.normals[5])
        waves = four(f.waves); bend = four(f.bend); spot = four(f.spot); shift = Qt.vector2d(f.shift[0], f.shift[1])
        light = Qt.vector4d(f.angle, f.intensity, f.halo, f.fringe); radius = f.radius; line = f.line
    }
    Component.onCompleted: { rings = new Follow.Rings(); rings.t = 3; rings.drive = 5; rings.step(0.6, 0, false, false, true); show() }
    onSideChanged: if (rings) show()
    // With motion off the ring keeps its shape and only its brightness answers a voice.
    onLevelChanged: if (!Theme.motion && rings) { rings.step(0.05, level, on, mode === "processing", true); show() }
    FrameAnimation {
        id: clock
        property bool settling: false
        running: root.visible && Theme.motion && (root.on || settling) && root.Window.visibility !== Window.Minimized
        onTriggered: {
            root.late += frameTime
            if (root.late < 1 / 62) return
            root.rings.step(Math.min(0.05, root.late), root.level, root.mode === "listening" || root.mode === "speaking", root.mode === "processing", false)
            root.late = 0
            root.show()
            settling = !root.rings.quiet
        }
    }
    onOnChanged: clock.settling = true
}
