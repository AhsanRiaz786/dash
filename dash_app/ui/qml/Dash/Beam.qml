import QtQuick
import "voice.mjs" as Follow

// Light that says Dash works on this: round a card, or along the lower edge of a field.
Item {
    id: root
    property bool on: false
    property bool along: false        // along the lower edge, for a field that was just sent
    property real corner: 20
    property color surface: Theme.c.panel
    readonly property real dark: surface.hslLightness < 0.5 ? 1 : 0
    readonly property real vivid: along ? (dark ? 1.2 : 1.95) : (dark ? 1.2 : 1.5)
    property real clock: 0
    property real seen: on ? 1 : 0
    property vector4d now: Qt.vector4d(0.5, 1.5, 1, 1)
    property vector2d pulse: Qt.vector2d(1, 1)
    property matrix4x4 tone: matrix(0)
    property matrix4x4 haze: matrix(0)
    readonly property bool lit: seen > 0.01
    anchors.fill: parent
    Accessible.ignored: true
    visible: lit
    Behavior on seen { NumberAnimation { duration: Theme.ms(root.on ? 600 : 500); easing.type: Easing.InOutQuad } }

    function matrix(degrees) {
        const t = Follow.tone(degrees, 1.3, vivid)
        return Qt.matrix4x4(t[0][0], t[0][1], t[0][2], 0, t[1][0], t[1][1], t[1][2], 0, t[2][0], t[2][1], t[2][2], 0, 0, 0, 0, 1)
    }
    FrameAnimation {
        running: root.lit && Theme.motion && root.Window.visibility !== Window.Minimized
        onTriggered: {
            root.clock += frameTime
            const wide = root.along ? 13 : 30
            root.tone = root.matrix(-wide + 2 * wide * Follow.swing(root.clock / 12))
            if (!root.along) return
            const p = Follow.passing(root.clock)
            root.now = Qt.vector4d(p[0], p[1], p[2], p[3]); root.pulse = Qt.vector2d(p[4], p[5])
            root.haze = root.matrix(-23 + 46 * Follow.swing(root.clock / 8))
        }
    }
    ShaderEffect {
        anchors.fill: parent
        visible: !root.along
        opacity: root.seen
        property vector2d box: Qt.vector2d(width, height)
        property real corner: root.corner
        property real dark: root.dark
        property real turn: Theme.motion ? root.clock / 1.96 % 1 : 0.35
        property matrix4x4 tone: root.tone
        fragmentShader: "shaders/beam.frag.qsb"
    }
    ShaderEffect {
        anchors.fill: parent
        visible: root.along
        opacity: root.seen
        property vector2d box: Qt.vector2d(width, height)
        property real corner: root.corner
        property real dark: root.dark
        property vector4d now: root.now
        property matrix4x4 tone: root.tone
        fragmentShader: "shaders/line.frag.qsb"
    }
    Item {
        // The haze is soft, so it is drawn at a quarter of its size.
        anchors.fill: parent
        visible: root.along
        layer { enabled: visible; smooth: true; textureSize: Qt.size(Math.ceil(width / 4), Math.ceil(height / 4)) }
        opacity: root.seen
        ShaderEffect {
            anchors.fill: parent
            property vector2d box: Qt.vector2d(width, height)
            property real corner: root.corner
            property real dark: root.dark
            property vector4d now: root.now
            property vector2d pulse: root.pulse
            property matrix4x4 tone: root.haze
            fragmentShader: "shaders/spikes.frag.qsb"
        }
    }
}
