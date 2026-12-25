import QtQuick

// A slider that shows its value while you drag.
Item {
    id: root
    property real low: 0
    property real high: 100
    property real step: 1
    property real value: 0
    property string unit: ""
    property string name: ""
    readonly property bool dragging: mouse.pressed
    property real held: value
    readonly property real shown: dragging ? held : value
    // A share is drawn from 0 to 100, so the knob stands where the number says.
    readonly property real first: unit === "%" ? 0 : low
    readonly property real last: unit === "%" ? 100 : high
    readonly property real part: (shown - first) / (last - first)
    signal moved(real value)

    function write(v) { return (step < 1 ? v.toFixed(step < 0.1 ? 2 : 1) : Math.round(v)) + unit }
    function snap(v) { return Math.min(high, Math.max(low, Math.round(v / step) * step)) }

    implicitWidth: 230
    implicitHeight: 30
    opacity: enabled ? 1 : 0.4
    activeFocusOnTab: true
    Accessible.role: Accessible.Slider
    Accessible.name: name + ", " + write(shown)
    Keys.onLeftPressed: root.moved(snap(value - step))
    Keys.onRightPressed: root.moved(snap(value + step))

    Item {
        id: track
        anchors { left: parent.left; right: number.left; rightMargin: 14; verticalCenter: parent.verticalCenter }
        height: 30
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width; height: 5; radius: 2.5; color: Theme.c.sunk
            border { width: Theme.c.dark ? 1 : 0; color: Theme.c.line }
        }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(5, knob.x + knob.width / 2); height: 5; radius: 2.5; color: Theme.c.brand
        }
        Rectangle {
            id: knob
            width: 18; height: 18; radius: 9
            anchors.verticalCenter: parent.verticalCenter
            x: root.part * (track.width - width)
            color: Theme.c.raised
            border { width: 2; color: Theme.c.brand }
            scale: mouse.pressed ? 1.22 : mouse.containsMouse ? 1.1 : 1
            Behavior on scale { NumberAnimation { duration: Theme.ms(200); easing.type: Easing.OutBack } }
            Behavior on x { enabled: Theme.motion && !mouse.pressed; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            FocusRing { target: root; anchors.fill: knob; radius: 12 }
        }
        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            preventStealing: true
            function at(x) { return root.snap(root.first + (x - 9) / (width - 18) * (root.last - root.first)) }
            onPressed: event => root.held = at(event.x)
            onPositionChanged: event => { if (pressed) root.held = at(event.x) }
            onReleased: root.moved(root.held)
        }
    }
    Txt {
        id: number
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        width: 52; horizontalAlignment: Text.AlignRight
        text: root.write(root.shown); kind: "strong"; wrapMode: Text.NoWrap
        font.features: { "tnum": 1 }
    }
}
