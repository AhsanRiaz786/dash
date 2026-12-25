import QtQuick

// The face of a chip or a round button: a light fill, a thin ring and a line of light along the top.
ShaderEffect {
    id: root
    property var pal: Theme.c
    property bool lit: false          // the pointer is on it
    property real corner: height / 2
    property color fill: pal.chip
    property color line: pal.chipLine
    property color gleam: pal.chipTop
    property color wash: Qt.alpha(pal.dark ? "#FFFFFF" : "#000000", light)
    property real light: lit ? (pal.dark ? 0.04 : 0.03) : 0
    property vector2d box: Qt.vector2d(width, height)
    Accessible.ignored: true
    fragmentShader: Qt.resolvedUrl("shaders/chip.frag.qsb")
    Behavior on light { NumberAnimation { duration: Theme.ms(150) } }
}
