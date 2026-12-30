import QtQuick
import Dash

// Colour around the screen while a microphone or the meeting is heard. Clicks go through it.
Window {
    id: root
    objectName: "frame"
    property bool on: false
    property bool steady: false          // no voice to follow: it greets, then stays as a thin line
    property bool hide: false
    property real level: 0
    property var display: Application.screens[0]
    readonly property bool lit: on || all.opacity > 0.01
    property bool settled: false
    transientParent: null
    title: "Dash is listening"
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput | Qt.NoDropShadowWindowHint
    color: "transparent"
    screen: display
    x: display.virtualX; y: display.virtualY
    width: display.width; height: display.height - 1     // a window as large as the screen counts as a full-screen app
    visible: lit && !hide
    onVisibleChanged: if (visible) Desk.guard(root)
    Timer { running: root.on && root.steady; interval: 2600; onTriggered: root.settled = true }
    onSteadyChanged: settled = false
    signal gone()
    onLitChanged: if (!lit) gone()

    Item {
        id: all
        property bool there: false
        Component.onCompleted: there = true
        anchors.fill: parent
        opacity: root.on && there ? root.settled ? 0.5 : 1 : 0
        scale: root.on && there ? 1 : 1.012
        Behavior on opacity { NumberAnimation { duration: Theme.ms(root.settled && root.on ? 900 : 280); easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(420); easing.type: Easing.OutCubic } }
        component Light: Rectangle {
            property bool across: false
            property bool flip: false
            readonly property color near: Qt.alpha(Theme.c.warm, 0.42)
            readonly property color far: Qt.alpha(Theme.c.warm, 0)
            gradient: Gradient {
                orientation: across ? Gradient.Horizontal : Gradient.Vertical
                GradientStop { position: 0; color: flip ? far : near }
                GradientStop { position: 1; color: flip ? near : far }
            }
        }
        Item {
            anchors.fill: parent
            opacity: root.settled ? 0 : root.steady ? 0.7 : 0.35 + 0.65 * Math.min(1, root.level)
            Behavior on opacity { NumberAnimation { duration: Theme.ms(root.steady ? 900 : 90) } }
            Light { width: parent.width; height: 34 }
            Light { width: parent.width; height: 34; anchors.bottom: parent.bottom; flip: true }
            Light { width: 34; height: parent.height; across: true }
            Light { width: 34; height: parent.height; anchors.right: parent.right; across: true; flip: true }
        }
        Rectangle { anchors.fill: parent; color: "transparent"; radius: 12; border { width: root.settled ? 2 : 4; color: Theme.c.warm } }
    }
}
