import QtQuick

// Unfolds what is inside with a small bounce, and folds it away again. The content follows a beat later.
Item {
    id: root
    default property alias inside: slot.data
    property bool open: false
    // Folded away it takes the room between two rows with it, so nothing jumps at the end.
    readonly property real gap: parent?.spacing ?? 0
    implicitHeight: open ? slot.childrenRect.height : -gap
    visible: open || height > 0.5 - gap
    clip: height < slot.childrenRect.height
    enabled: open
    Behavior on implicitHeight {
        enabled: Theme.motion
        NumberAnimation { duration: root.open ? 440 : 260; easing { type: root.open ? Easing.OutBack : Easing.OutCubic; overshoot: 0.9 } }
    }
    Item {
        id: slot
        width: parent.width; height: childrenRect.height
        opacity: root.open ? 1 : 0
        Behavior on opacity { SequentialAnimation { PauseAnimation { duration: Theme.ms(root.open ? 70 : 0) } NumberAnimation { duration: Theme.ms(root.open ? 260 : 150) } } }
        transform: Translate {
            y: root.open ? 0 : -14
            Behavior on y { enabled: Theme.motion; NumberAnimation { duration: root.open ? 480 : 240; easing.type: Easing.OutCubic } }
        }
    }
}
