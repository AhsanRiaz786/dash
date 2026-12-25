import QtQuick

// The logo: the puff at rest.
Item {
    property int size: 28
    property bool seat: false       // on a strong colour it sits on a light circle
    width: size; height: size
    Rectangle { visible: parent.seat; anchors.centerIn: parent; width: parent.size * 1.24; height: width; radius: width / 2; color: Theme.c.moon }
    Image {
        anchors.fill: parent; source: "image://puff/mark"; mipmap: true
        sourceSize: Qt.size(Math.ceil(parent.size * Screen.devicePixelRatio), Math.ceil(parent.size * Screen.devicePixelRatio))
    }
    Accessible.ignored: true
}
