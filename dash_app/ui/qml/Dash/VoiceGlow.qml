import QtQuick
import "voice.mjs" as Follow

// Light along the lower edge of whatever it fills, lifted by a voice. `small` is for a pill.
ShaderEffect {
    id: root
    property bool on: false           // someone listens to a voice
    property bool small: false
    property real level: 0
    property real corner: 20
    property color surface: Theme.c.raised
    property real dark: surface.hslLightness < 0.5 ? 1 : 0
    property vector2d box: Qt.vector2d(width, height)
    property matrix4x4 tone
    property vector4d l0; property vector4d l1; property vector4d l2; property vector4d l3
    property vector4d inner; property vector4d stroke; property vector4d bloom
    property vector4d range; property vector4d band; property vector4d bell; property vector4d line; property vector4d wash; property vector4d warp
    property real high: 1
    property var field: null
    readonly property bool lit: opacity > 0.01
    Accessible.ignored: true
    opacity: on ? 1 : 0
    visible: lit
    fragmentShader: Qt.resolvedUrl("shaders/glow.frag.qsb")
    Behavior on opacity { NumberAnimation { duration: Theme.ms(root.on ? 600 : 500); easing.type: Easing.InOutQuad } }

    function four(a, b) { return b ? Qt.vector4d(a[0], a[1], b[0], b[1]) : Qt.vector4d(a[0], a[1], a[2] ?? 0, a[3] ?? 0) }
    function show(dt, still) {
        if (!field) field = new Follow.Field(small, dark > 0)
        field.step(dt, on ? level : 0, still)
        const f = field.frame(width, height), t = f.tone
        l0 = four(f.lobes[0], f.lobes[1]); l1 = four(f.lobes[2], f.lobes[3]); l2 = four(f.lobes[4], f.lobes[5]); l3 = four(f.lobes[6])
        inner = four(f.inner); stroke = four(f.stroke); bloom = four(f.bloom); range = four(f.range); band = four(f.band); bell = four(f.bell)
        line = four(f.line); wash = four(f.wash); warp = four(f.warp); high = f.high
        tone = Qt.matrix4x4(t[0][0], t[0][1], t[0][2], 0, t[1][0], t[1][1], t[1][2], 0, t[2][0], t[2][1], t[2][2], 0, 0, 0, 0, 1)
    }
    onSmallChanged: if (field) field.tune(small, dark > 0)
    onDarkChanged: if (field) field.tune(small, dark > 0)
    onOnChanged: if (on && field) { field.level = 0; field.bands = [0, 0, 0] }
    onLevelChanged: if (!Theme.motion && lit) show(0.3, true)
    onLitChanged: if (lit) show(0, !Theme.motion)
    FrameAnimation { running: root.lit && Theme.motion && root.Window.visibility !== Window.Minimized; onTriggered: root.show(Math.min(0.05, frameTime), false) }
}
