import QtQuick
import QtQuick.Effects

// The surface of menus, dialogs and messages: hairline, top light, one low shadow.
Item {
    id: root
    property real radius: 16
    property var pal: Theme.c
    property color color: pal.raised
    RectangularShadow {
        anchors.fill: parent
        offset.y: 10; blur: 30; spread: -6
        radius: root.radius
        color: root.pal.shade
    }
    Rectangle {
        anchors.fill: parent
        radius: root.radius
        color: root.color
        border { width: 1; color: root.pal.line }
        Rectangle { x: root.radius; y: 1; width: parent.width - root.radius * 2; height: 1; color: root.pal.topLight }
    }
}
