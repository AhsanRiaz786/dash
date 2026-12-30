import QtQuick

// A row of dots that a voice pulls into lines. `busy` sends a small wave through them instead.
Row {
    id: root
    property bool on: false
    property bool busy: false
    property real level: 0
    property color color: Theme.c.warm
    property int count: 11
    property var heights: Array(count).fill(0)
    property real beat: 0
    spacing: 4
    height: 24
    Accessible.ignored: true
    onOnChanged: heights = Array(count).fill(0)
    Timer { running: root.on && root.visible; repeat: true; interval: 55; onTriggered: root.heights = Theme.motion ? [...root.heights.slice(1), Math.min(1, root.level)] : Array(root.count).fill(Math.min(1, root.level)) }
    NumberAnimation on beat { running: root.busy && root.visible && Theme.motion; from: -2; to: root.count + 2; duration: 900; loops: Animation.Infinite }
    Repeater {
        model: root.count
        Rectangle {
            required property int index
            readonly property real bell: 0.5 + 0.5 * Math.sin(Math.PI * (index + 0.5) / root.count)
            readonly property real wave: root.busy ? Math.max(0, 1 - Math.abs(root.beat - index) / 2) : 0
            anchors.verticalCenter: parent.verticalCenter
            width: 3; radius: 1.5
            height: 3 + 19 * (root.on ? root.heights[index] * bell : wave * 0.35)
            color: root.color
            opacity: root.on || root.busy ? 0.55 + 0.45 * Math.max(wave, root.on ? root.heights[index] : 0) : 0.4
            Behavior on height { NumberAnimation { duration: Theme.ms(70) } }
        }
    }
}
