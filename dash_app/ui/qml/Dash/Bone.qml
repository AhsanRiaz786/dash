import QtQuick

// A line of text that has not arrived yet.
Rectangle {
    id: root
    property var pal: Theme.c
    implicitHeight: 9
    radius: 4.5
    color: pal.dark ? "#24454C" : pal.sunk
    SequentialAnimation on opacity {
        running: root.visible && Theme.motion
        loops: Animation.Infinite
        NumberAnimation { from: 1; to: 0.45; duration: 620; easing.type: Easing.InOutSine }
        NumberAnimation { from: 0.45; to: 1; duration: 620; easing.type: Easing.InOutSine }
    }
}
