import QtQuick

// A button that is only an icon. `hint` is its name for screen readers and the tooltip.
Item {
    id: root
    property string icon: ""
    property string hint: ""
    property bool on: false
    property bool bare: false
    property bool chip: false         // with the face of a chip, on everything the agent shows
    property int size: chip ? 36 : 34
    property int iconSize: chip ? 16 : 17
    property var pal: Theme.c
    property color ink: on ? pal.brand : pal.soft
    property bool fill: icon === "square"
    property bool pressed_: false     // no tooltip over what the press just changed
    signal clicked()

    implicitWidth: size
    implicitHeight: size
    opacity: enabled ? 1 : 0.35
    activeFocusOnTab: true
    scale: mouse.pressed ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }

    Accessible.role: Accessible.Button
    Accessible.name: hint
    Accessible.onPressAction: root.clicked()
    Keys.onSpacePressed: root.clicked()
    Keys.onReturnPressed: root.clicked()

    FocusRing { target: root; anchors.margins: -4; radius: height / 2; pal: root.pal }
    ChipFace { visible: root.chip && !root.on; anchors.fill: parent; pal: root.pal; lit: mouse.containsMouse && root.enabled }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        visible: root.on || !root.chip
        color: root.on ? root.pal.tint : root.pal.ink
        opacity: root.on ? 1 : mouse.containsMouse ? 0.08 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
    }
    LiveIcon {
        anchors.centerIn: parent
        name: root.icon; size: root.iconSize; fill: root.fill; chosen: root.on
        lively: mouse.containsMouse && root.enabled
        color: mouse.containsMouse && !root.on ? root.pal.ink : root.ink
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
