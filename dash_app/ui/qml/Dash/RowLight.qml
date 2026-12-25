import QtQuick

// The one highlight of a list. It glides to the row under the pointer.
// It has no size of its own, so a list is never taller than its rows.
Item {
    id: root
    property Item over: null
    property Item last: null
    property bool gliding: false
    property real gap: 4
    width: parent ? parent.width : 0; height: 0
    onOverChanged: {
        if (!over) return
        gliding = Theme.motion && light.opacity > 0.1     // from nowhere it simply appears in place
        last = over
    }
    Rectangle {
        id: light
        x: root.gap; y: root.last ? root.last.y + root.gap : 0
        width: root.width - root.gap * 2
        height: root.last ? Math.max(0, root.last.height - root.gap * 2) : 0
        radius: Theme.radius - root.gap
        color: Theme.c.ink
        opacity: root.over ? 0.05 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
        Behavior on y { enabled: root.gliding; Spring {} }
        Behavior on height { enabled: root.gliding; Spring {} }
    }
}
