import QtQuick

// Unfolds what is inside, and folds it away again.
Item {
    id: root
    default property alias inside: slot.data
    property bool open: false
    implicitHeight: open ? slot.childrenRect.height : 0
    visible: open || height > 0.5
    clip: height < slot.childrenRect.height
    enabled: open
    opacity: open ? 1 : 0
    Behavior on implicitHeight { enabled: Theme.motion; NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
    Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
    Item { id: slot; width: parent.width; height: childrenRect.height }
}
