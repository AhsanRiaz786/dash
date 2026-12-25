import QtQuick

// A small ball of dots that says what Dash is doing. At rest the dots form the dash.
ShaderEffect {
    id: root
    property string mode: "rest"      // rest, listening, thinking, writing
    property real side: 20
    property color ink: Theme.c.ink
    property real level: 0
    property real clock: 1
    property real line: mode === "thinking" || mode === "listening" ? 0 : 1
    property real wave: mode === "writing" ? 1 : 0
    property real grain: side < 30 ? 0.13 : 0.085
    property real size: width * Screen.devicePixelRatio
    width: side; height: side
    Accessible.ignored: true
    fragmentShader: Qt.resolvedUrl("shaders/orb.frag.qsb")
    Behavior on line { NumberAnimation { duration: Theme.ms(460); easing.type: Easing.InOutCubic } }
    Behavior on wave { NumberAnimation { duration: Theme.ms(300) } }
    FrameAnimation {
        running: root.visible && Theme.motion && (root.mode !== "rest" || root.line < 0.999)
        onTriggered: root.clock += frameTime * (root.mode === "listening" ? 0.45 + root.level * 2 : 1.25)
    }
}
