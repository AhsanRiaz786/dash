import QtQuick

// Brings its content in: a small rise, one after another.
Item {
    id: root
    default property alias inside: slot.data
    property int order: 0
    property bool shown: true
    property real rise: 22
    property int side: 0                // -1 or 1: comes in from that side instead of from below
    implicitHeight: slot.childrenRect.height
    implicitWidth: slot.childrenRect.width
    Item {
        id: slot
        width: parent.width; height: parent.height
        opacity: 0
        transform: Translate { id: shift; property real far: root.rise; x: far * root.side; y: root.side ? 0 : far }
    }
    function play() { if (!Theme.motion) { slot.opacity = 1; shift.far = 0 } else arrive.restart() }
    Component.onCompleted: if (shown) { if (Theme.calm) { slot.opacity = 1; shift.far = 0 } else play() }
    onShownChanged: if (shown) play(); else { arrive.stop(); slot.opacity = 0; shift.far = rise }
    SequentialAnimation {
        id: arrive
        PauseAnimation { duration: Math.min(root.order, 12) * 34 }
        ParallelAnimation {
            NumberAnimation { target: slot; property: "opacity"; from: 0; to: 1; duration: 240; easing.type: Easing.OutCubic }
            NumberAnimation { target: shift; property: "far"; from: root.rise; to: 0; duration: 560; easing { type: Easing.OutBack; overshoot: 0.8 } }
        }
    }
}
