import QtQuick

Image {
    property string name: ""
    property int size: 18
    property color color: Theme.c.ink
    property bool fill: false      // solid, for what is kept or running
    property bool chosen: false    // a soft area behind the lines

    width: size
    height: size
    sourceSize: Qt.size(size * Screen.devicePixelRatio, size * Screen.devicePixelRatio)
    source: name ? "image://icon/" + name + "/" + String(color).slice(-6) + (fill ? "/solid" : chosen ? "/chosen" : "") : ""
    Accessible.ignored: true
}
