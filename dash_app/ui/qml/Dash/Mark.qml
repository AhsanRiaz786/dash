import QtQuick

// The logo: the puff at rest.
Image {
    property int size: 28
    width: size; height: size
    source: "image://puff/mark"; mipmap: true
    sourceSize: Qt.size(Math.ceil(size * Screen.devicePixelRatio), Math.ceil(size * Screen.devicePixelRatio))
    Accessible.ignored: true
}
