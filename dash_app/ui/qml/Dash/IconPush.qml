import QtQuick

// A button that is only an icon. `hint` is its name for screen readers and the tooltip.
Item {
    id: root
    property string icon: ""
    property string hint: ""
    property bool on: false
    property bool bare: false
    property int size: 34
    property int iconSize: 17
    property var pal: Theme.c
    property color ink: on ? pal.brand : pal.soft
    property bool fill: false
    property bool pressed_: false     // no tooltip over what the press just changed
    signal clicked()

    implicitWidth: size
    implicitHeight: size
    opacity: enabled ? 1 : 0.35
    activeFocusOnTab: true
    scale: mouse.pressed ? 0.9 : 1
    Behavior on scale { enabled: Theme.motion; NumberAnimation { duration: mouse.pressed ? 80 : 300; easing.type: Easing.OutBack } }

    Accessible.role: Accessible.Button
    Accessible.name: hint
    Accessible.onPressAction: root.clicked()
    Keys.onSpacePressed: root.clicked()
    Keys.onReturnPressed: root.clicked()

    FocusRing { target: root; radius: 11; pal: root.pal }
    Rectangle {
        anchors.fill: parent
        radius: 10
        color: root.on ? root.pal.tint : root.pal.ink
        opacity: root.on ? 1 : mouse.containsMouse ? 0.08 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
    }
    Icon {
        anchors.centerIn: parent
        name: root.icon; size: root.iconSize; fill: root.fill
        color: mouse.containsMouse && !root.on ? root.pal.ink : root.ink
        scale: mouse.containsMouse ? 1.1 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: { root.pressed_ = true; root.clicked() }
        onExited: root.pressed_ = false
    }
    Hint { text: root.hint; shown: mouse.containsMouse && !mouse.pressed && !root.pressed_ && root.enabled; pal: root.pal }
}
