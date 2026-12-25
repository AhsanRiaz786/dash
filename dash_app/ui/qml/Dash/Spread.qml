import QtQuick

// Changes the theme: the new colours grow as a circle from the switch that was pressed.
Item {
    id: root
    property Item stage
    property point from: Qt.point(40, 40)
    readonly property bool busy: effect.visible
    property bool ready: false
    anchors.fill: parent
    function change() {
        if (!Theme.motion || !Window.window || !Window.window.visible || Window.window.visibility === Window.Minimized) { end(); return }
        grow.stop(); ready = false
        effect.reach = 0; effect.visible = true
        picture.scheduleUpdate(); late.restart()
    }
    function begin() { if (ready) return; ready = true; late.stop(); Theme.shown = Theme.wanted; grow.restart() }
    function end() { grow.stop(); late.stop(); effect.visible = false; Theme.shown = Theme.wanted }
    Timer { id: late; interval: 160; onTriggered: root.begin() }       // the picture never came, so go on without
    ShaderEffectSource { id: picture; sourceItem: root.stage; live: false; width: root.width; height: root.height; visible: false; onScheduledUpdateCompleted: if (effect.visible) root.begin() }
    ShaderEffect {
        id: effect
        anchors.fill: parent; visible: false
        property var source: picture
        property real reach: 0
        property size size: Qt.size(width, height)
        property point from: root.from
        fragmentShader: "shaders/spread.frag.qsb"
    }
    NumberAnimation {
        id: grow
        target: effect; property: "reach"; from: 0; duration: 560; easing.type: Easing.InOutCubic
        to: Math.hypot(Math.max(root.from.x, root.width - root.from.x), Math.max(root.from.y, root.height - root.from.y)) + 4
        onFinished: effect.visible = false
    }
}
