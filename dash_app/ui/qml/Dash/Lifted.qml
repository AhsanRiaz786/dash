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
        color: root.pal.glass ? "transparent" : root.color
        border { width: root.pal.glass ? 0 : 1; color: root.pal.line }
        Glass { pal: root.pal; radius: root.radius; color: root.color; much: 0.86; lens: 14 }
        TopLight { visible: !root.pal.glass; light: root.pal.topLight; corner: root.radius }
    }
}
