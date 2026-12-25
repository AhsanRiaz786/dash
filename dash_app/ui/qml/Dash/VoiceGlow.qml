import QtQuick

// Light along the bottom edge of whatever it fills. `level` lifts it; `working` makes it travel.
ShaderEffect {
    id: root
    property bool on: false           // a voice is being heard
    property bool working: false
    property real corner: 18
    property real reach: 70
    property real level: 0
    property real loud: on ? Math.min(1, 0.22 + level * 1.1) : 0
    property real sweep: working ? 1 : 0
    property real clock: 0
    property vector2d box: Qt.vector2d(width, height)
    property color one: "#FF6A2B"
    property color two: "#F2487A"
    property color three: "#7DB4F5"
    readonly property bool lit: opacity > 0.01
    Accessible.ignored: true
    opacity: on || working ? 1 : 0
    visible: lit
    fragmentShader: Qt.resolvedUrl("shaders/glow.frag.qsb")
    onLevelChanged: if (Theme.motion) loud = on ? Math.min(1, 0.22 + level * 1.1) : 0
    onOnChanged: loud = on ? 0.3 : 0
    Behavior on loud { enabled: Theme.motion; SmoothedAnimation { velocity: 4; maximumEasingTime: 130 } }
    Behavior on sweep { NumberAnimation { duration: Theme.ms(420); easing.type: Easing.InOutCubic } }
    Behavior on opacity { NumberAnimation { duration: Theme.ms(260) } }
    FrameAnimation { running: root.lit && Theme.motion; onTriggered: root.clock += frameTime }
}
