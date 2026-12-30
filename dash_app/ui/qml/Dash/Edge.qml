import QtQuick

// The light of the pointer on a card. The edge lights up near it, and a spark runs round. Mouse only, and not without movement.
Item {
    id: root
    property real radius: Theme.radius
    property bool active: true
    property var pal: Theme.c
    readonly property bool lit: active && Theme.motion && hover.hovered
    anchors.fill: parent
    z: 3      // above what can be pressed, which would keep the pointer for itself
    HoverHandler { id: hover; acceptedDevices: PointerDevice.Mouse; enabled: root.active }
    ShaderEffect {
        anchors.fill: parent
        opacity: root.lit ? 1 : 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        property real radius: root.radius
        property real inner: root.pal.dark ? 0.1 : 0.12
        property real reach: 120
        property size size: Qt.size(width, height)
        property point point: Qt.point(hover.point.position.x, hover.point.position.y)
        property color ink: root.pal.festive ? root.pal.brand : root.pal.warm
        property real turn: 0
        NumberAnimation on turn { running: root.lit; from: 0; to: 1; duration: 2600; loops: Animation.Infinite }
        fragmentShader: "shaders/edge.frag.qsb"
    }
}
