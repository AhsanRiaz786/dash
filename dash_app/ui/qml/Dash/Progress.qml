import QtQuick

// A line that fills. Without a value it shows that work is going on.
Item {
    id: root
    property real value: 0
    property bool unknown: false
    property color ink: Theme.c.brand
    property color track: Theme.c.sunk
    implicitHeight: 5
    implicitWidth: 200
    Accessible.role: Accessible.ProgressBar
    Accessible.name: unknown ? "Working" : Math.round(value * 100) + " percent"
    Rectangle { anchors.fill: parent; radius: height / 2; color: root.track; border { width: Theme.c.dark ? 1 : 0; color: Theme.c.line } }
    Rectangle {
        height: parent.height; radius: height / 2; color: root.ink
        width: root.unknown ? parent.width * 0.3 : Math.max(height, parent.width * Math.min(1, root.value))
        x: root.unknown ? slide * (parent.width - width) : 0
        property real slide: 0
        SequentialAnimation on slide {
            running: root.unknown && root.visible && Theme.motion
            loops: Animation.Infinite
            NumberAnimation { to: 1; duration: 800; easing.type: Easing.InOutCubic }
            NumberAnimation { to: 0; duration: 800; easing.type: Easing.InOutCubic }
        }
        Behavior on width { enabled: Theme.motion && !root.unknown; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
    }
}
