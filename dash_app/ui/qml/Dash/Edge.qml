import QtQuick

// The light of the pointer on a card. The edge lights up near it. Mouse only, and not without movement.
// The bold themes are flat, so they go without.
Item {
    id: root
    property real radius: Theme.radius
    property bool active: true
    property var pal: Theme.c
    readonly property bool lit: active && !pal.bold && Theme.motion && hover.hovered
    anchors.fill: parent
    HoverHandler { id: hover; acceptedDevices: PointerDevice.Mouse; enabled: root.active && !root.pal.bold }
    ShaderEffect {
        anchors.fill: parent
        opacity: root.lit ? 1 : 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        property real radius: root.radius
        property real inner: root.pal.dark ? 0.09 : 0.1
        property real reach: 120
        property size size: Qt.size(width, height)
        property point point: Qt.point(hover.point.position.x, hover.point.position.y)
        property color ink: root.pal.warm
        fragmentShader: "shaders/edge.frag.qsb"
    }
}
