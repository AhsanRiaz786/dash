import QtQuick

// The container of everything the agent shows: round corners, a thin ring and a wide soft light inside.
Rectangle {
    id: root
    property var pal: Theme.c
    radius: 20
    color: pal.panel
    border { width: 1; color: pal.ring }
    Glass { visible: active && root.color.a > 0; pal: root.pal; radius: root.radius; color: root.color; much: 0.78 }
    ShaderEffect {
        anchors.fill: parent
        property color ink: root.pal.halo
        property vector2d box: Qt.vector2d(width, height)
        property real corner: root.radius
        fragmentShader: "shaders/halo.frag.qsb"
    }
}
