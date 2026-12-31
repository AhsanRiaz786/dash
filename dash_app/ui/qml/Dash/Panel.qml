import QtQuick

// The one card style: hairline, light along the top, and an edge that lights up near the pointer.
Item {
    id: root
    default property alias inside: slot.data
    property real pad: 20
    property bool light: true
    property bool bare: false          // only the contents, for a row inside another card
    property color color: Theme.c.panel
    property real radius: Theme.radius
    implicitHeight: slot.childrenRect.height + pad * 2
    implicitWidth: 320

    Rectangle {
        anchors.fill: parent; visible: !root.bare && !Theme.c.glass
        radius: root.radius
        color: root.color
        border { width: 1; color: Theme.c.line }
    }
    Glass { active: Theme.c.glass && !root.bare; radius: root.radius; color: root.color }
    TopLight { visible: !root.bare && !Theme.c.glass; corner: root.radius }
    Edge { radius: root.radius; active: root.light && !root.bare }
    Item { id: slot; x: root.pad; y: root.pad; width: parent.width - root.pad * 2; height: parent.height - root.pad * 2 }
}
