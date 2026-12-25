import QtQuick

// The one highlight of a list. It glides to the row under the pointer.
Rectangle {
    id: root
    property Item over: null
    property Item last: null
    property bool gliding: false
    property real gap: 4
    onOverChanged: {
        if (!over) return
        gliding = Theme.motion && opacity > 0.1     // from nowhere it simply appears in place
        last = over
    }
    x: gap; y: last ? last.y + gap : 0
    width: parent ? parent.width - gap * 2 : 0
    height: last ? Math.max(0, last.height - gap * 2) : 0
    radius: Theme.radius - gap
    color: Theme.c.ink
    opacity: over ? 0.05 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
    Behavior on y { enabled: root.gliding; SpringAnimation { spring: 4.8; damping: 0.45; mass: 0.65 } }
    Behavior on height { enabled: root.gliding; SpringAnimation { spring: 4.8; damping: 0.5; mass: 0.65 } }
}
