import QtQuick

Image {
    property string name: ""
    property int size: 18
    property color color: Theme.c.ink
    property real weight: 1.75
    property bool fill: false

    width: size
    height: size
    sourceSize: Qt.size(size * Screen.devicePixelRatio, size * Screen.devicePixelRatio)
    source: name ? "image://icon/" + name + "/" + String(color).slice(-6) + "/" + weight + (fill ? "/fill" : "") : ""
    Accessible.ignored: true
}
