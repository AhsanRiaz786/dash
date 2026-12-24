import QtQuick
import QtQuick.Effects

// The one card style. A soft light follows the pointer over it.
Item {
    id: root
    default property alias inside: slot.data
    property real pad: 20
    property bool light: true
    property color color: Theme.c.panel
    implicitHeight: slot.childrenRect.height + pad * 2
    implicitWidth: 320

    Rectangle {
        id: face
        anchors.fill: parent
        radius: Theme.radius
        color: root.color
        border { width: 1; color: Theme.c.line }
    }
    Item {
        anchors { fill: parent; margins: 1 }
        visible: root.light && hover.hovered && Theme.motion
        layer.enabled: visible
        layer.effect: MultiEffect { maskEnabled: true; maskSource: mask }
        Rectangle {
            width: 420; height: 420; radius: 210
            x: hover.point.position.x - 210; y: hover.point.position.y - 210
            gradient: null
            color: "transparent"
            Image { anchors.fill: parent; source: "glow.svg"; sourceSize: Qt.size(420, 420); opacity: Theme.c.dark ? 0.1 : 0.55 }
        }
    }
    Item { id: mask; anchors { fill: parent; margins: 1 } layer.enabled: true; visible: false; Rectangle { anchors.fill: parent; radius: Theme.radius - 1 } }
    Rectangle { x: Theme.radius; y: 1; width: parent.width - Theme.radius * 2; height: 1; color: Theme.c.topLight }
    HoverHandler { id: hover; acceptedDevices: PointerDevice.Mouse; enabled: root.light }
    Item { id: slot; x: root.pad; y: root.pad; width: parent.width - root.pad * 2; height: parent.height - root.pad * 2 }
}
