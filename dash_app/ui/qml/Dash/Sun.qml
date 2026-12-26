import QtQuick

// The large shape of a bold theme: a flat circle, or a cloud of down in the soft one.
Item {
    id: root
    property color color: Theme.c.moon
    height: width
    Accessible.ignored: true
    Rectangle { visible: !Theme.c.plump; anchors.fill: parent; radius: width / 2; color: root.color }
    Image {
        visible: Theme.c.plump; anchors.fill: parent; mipmap: true
        source: Theme.c.plump ? "image://puff/small/" + String(root.color).slice(-6) : ""
        sourceSize: Qt.size(Math.min(1400, Math.ceil(width * Screen.devicePixelRatio)), Math.min(1400, Math.ceil(width * Screen.devicePixelRatio)))
    }
}
