import QtQuick

// Glass in front of the drifting drops, only in the glass theme. Without `lens` it is the drops themselves.
Loader {
    id: root
    property var pal: Theme.c
    property real radius: 0
    property real lens: 18
    property real much: 0.7              // how much of its own colour the glass has
    property color color: pal.panel
    property real fade: 0
    anchors.fill: parent
    active: pal.glass
    visible: active
    // A page that is on its way in is drawn as a picture of its own, which begins somewhere else.
    property var sheets: []
    readonly property Item sheet: { for (const one of sheets) if (one.apart) return one; return null }
    readonly property point origin: sheet ? sheet.place : Qt.point(0, 0)
    onActiveChanged: seek()
    Component.onCompleted: seek()
    function seek() {
        if (!active) return
        const found = []
        for (let up = parent; up; up = up.parent) if (up.apart !== undefined) found.push(up)
        sheets = found
    }
    sourceComponent: ShaderEffect {
        readonly property var pond: Theme.pond
        property real time: pond.time
        property real dots: Screen.devicePixelRatio
        property real radius: Math.min(root.radius, width / 2, height / 2)
        property real lens: Math.min(root.lens, height / 2)
        property real frost: 0.75
        property real much: root.pal.dark ? 0.4 : 0.24
        property real fade: root.fade
        property real wave: pond.wave
        property real shine: root.pal.dark ? 0.42 : 0.75
        property real life: Theme.motion ? 1 : 0
        property size size: Qt.size(width, height)
        property point origin: root.origin
        property real tall: GraphicsInfo.api === GraphicsInfo.OpenGL && !root.sheet ? Window.height : 0    // a picture of its own is turned already
        property size whole: Qt.size(Window.width, Window.height)
        property point near: Qt.point(pond.x, pond.y)
        property point poke: pond.poke
        property color ground: root.pal.bg
        property color tint: Qt.alpha(root.color, root.much)
        property color one: root.pal.lightOne
        property color two: root.pal.lightTwo
        property color three: root.pal.lightThree
        fragmentShader: Qt.resolvedUrl("shaders/glass.frag.qsb")
    }
}
