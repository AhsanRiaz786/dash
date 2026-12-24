import QtQuick

// Shows where the keyboard is. A mouse click never shows it.
Rectangle {
    property Item target: parent
    property var pal: Theme.c
    property bool shown: target.activeFocus

    anchors.fill: target
    anchors.margins: -3
    color: "transparent"
    border.width: 2
    border.color: pal.brand
    opacity: shown && Window.window && Window.window.keyboard ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: Theme.ms(120) } }
}
