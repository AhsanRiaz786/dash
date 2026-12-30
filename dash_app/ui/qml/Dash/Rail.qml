import QtQuick

// The slim bar beside something that scrolls. It can be pulled, and it is there only when there is more to see.
Rectangle {
    id: root
    property Flickable of
    property bool gliding: false
    property var pal: Theme.c
    readonly property bool pulled: grab.pressed
    signal held()
    readonly property real part: of.height / Math.max(of.contentHeight, 1)
    readonly property real end: Math.max(0, of.contentHeight - of.height)
    visible: part < 1
    width: 5; radius: 2.5
    height: Math.max(36, of.height * part)
    color: pal.faint
    opacity: of.moving || gliding || grab.containsMouse || grab.pressed ? 0.7 : 0.3
    Behavior on opacity { NumberAnimation { duration: Theme.ms(260) } }
    MouseArea {
        id: grab
        property real from: 0
        anchors { fill: parent; margins: -4 }
        hoverEnabled: true
        preventStealing: true
        onPressed: event => { from = event.y; root.held() }
        onPositionChanged: event => { if (pressed) root.of.contentY = Math.max(0, Math.min(root.end, root.of.contentY + (event.y - from) / root.of.height * root.of.contentHeight)) }
    }
}
