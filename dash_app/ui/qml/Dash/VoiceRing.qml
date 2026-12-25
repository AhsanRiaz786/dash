import QtQuick

// The centre of the Live page. A still line while Dash is off; it closes into a ring of
// light when Dash listens, bends with a voice and turns while Dash works.
Item {
    id: root
    property string mode: "idle"      // idle, listening, hearing, working
    property real level: 0
    property real radius: 62
    readonly property bool on: mode !== "idle"
    property real curl: 0
    property real loud: 0
    property real clock: 0
    implicitWidth: radius * 6.8; implicitHeight: radius * 3
    Accessible.ignored: true

    Component.onCompleted: { curl = on ? 1 : 0; loud = Qt.binding(() => mode === "hearing" ? Math.min(1, level * 1.25) : mode === "working" ? 0.16 : 0) }
    onOnChanged: curl = on ? 1 : 0
    Behavior on curl { NumberAnimation { duration: Theme.ms(root.on ? 780 : 560); easing.type: Easing.InOutCubic } }
    Behavior on loud { enabled: Theme.motion; SmoothedAnimation { velocity: 4.5; maximumEasingTime: 120 } }
    // The clock only runs while there is something to show.
    FrameAnimation {
        running: root.visible && Theme.motion && (root.on || root.curl > 0.001) && root.Window.visibility !== Window.Minimized
        onTriggered: root.clock += frameTime * (root.mode === "working" ? 3.4 : 0.8 + 2.4 * root.loud)
    }
    Repeater {
        model: 3
        ShaderEffect {
            required property int index
            anchors.fill: parent
            blending: true
            mesh: GridMesh { resolution: Qt.size(220, 1) }
            property real curl: root.curl
            property real level: root.loud
            property real clock: root.clock
            property real phase: [0.4, 2.5, 4.4][index]
            property real tilt: [0.16, 0.52, 0.74][index]
            property real radius: root.radius * [1, 0.97, 0.93][index]
            property real thick: 30
            // As a line the three lie on top of each other, so together they give one light.
            property real strength: [1, 0.72, 0.5][index] * (root.curl < 0.999 ? 0.45 + 0.55 * root.curl : 1)
            property vector2d box: Qt.vector2d(width, height)
            property real inked: Theme.c.hero.hslLightness > 0.6 ? 1 : 0
            property color one: Theme.c.lightOne
            property color two: Theme.c.lightTwo
            property color three: Theme.c.lightThree
            vertexShader: "shaders/ring.vert.qsb"
            fragmentShader: "shaders/ring.frag.qsb"
        }
    }
}
