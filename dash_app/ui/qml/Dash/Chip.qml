import QtQuick

// The small coloured square behind a heading's icon.
Rectangle {
    property string name: ""
    property bool on: false
    property color tone: Theme.c.brand
    width: 26; height: 26; radius: 8
    color: on ? tone : Qt.alpha(tone, 0.14)
    Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
    Icon { anchors.centerIn: parent; name: parent.name; size: 15; color: parent.on ? Theme.c.overBrand : parent.tone }
}
