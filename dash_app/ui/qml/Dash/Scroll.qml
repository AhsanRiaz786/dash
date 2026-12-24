import QtQuick

// A scrolling page with a slim bar that appears while it is useful.
Flickable {
    id: root
    default property alias inside: column.data
    property real side: 36
    property real lead: 30
    property real most: 760
    property alias spacing: column.spacing
    clip: true
    contentHeight: column.implicitHeight + top * 2
    boundsBehavior: Flickable.StopAtBounds
    flickDeceleration: 4000
    Column {
        id: column
        x: Math.max(root.side, (root.width - width) / 2); y: root.lead
        width: Math.min(root.width - root.side * 2, root.most)
        spacing: 16
    }
    WheelHandler {
        // A mouse wheel moves the page in one eased step instead of a jump.
        acceptedDevices: PointerDevice.Mouse
        onWheel: event => {
            const from = glide.running ? glide.to : root.contentY
            glide.to = Math.max(0, Math.min(root.contentHeight - root.height, from - event.angleDelta.y * 1.1))
            glide.restart()
        }
    }
    NumberAnimation { id: glide; target: root; property: "contentY"; duration: Theme.ms(220); easing.type: Easing.OutCubic }
    Rectangle {
        parent: root
        readonly property real part: root.height / Math.max(root.contentHeight, 1)
        visible: part < 1
        anchors { right: parent.right; rightMargin: 4 }
        width: 5; radius: 2.5
        height: Math.max(36, root.height * part)
        y: 4 + (root.height - height - 8) * (root.contentY / Math.max(1, root.contentHeight - root.height))
        color: Theme.c.faint
        opacity: root.moving || glide.running || grab.containsMouse || grab.pressed ? 0.6 : 0.18
        Behavior on opacity { NumberAnimation { duration: Theme.ms(260) } }
        MouseArea {
            id: grab
            property real from: 0
            anchors { fill: parent; margins: -4 }
            hoverEnabled: true
            onPressed: event => from = event.y
            onPositionChanged: event => {
                if (pressed) root.contentY = Math.max(0, Math.min(root.contentHeight - root.height,
                    root.contentY + (event.y - from) / root.height * root.contentHeight))
            }
        }
    }
}
