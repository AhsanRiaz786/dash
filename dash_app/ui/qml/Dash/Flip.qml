import QtQuick

// On or off. The knob stretches as it slides.
Item {
    id: root
    property bool on: false
    property string name: ""
    signal toggled(bool on)

    implicitWidth: 44
    implicitHeight: 26
    opacity: enabled ? 1 : 0.4
    activeFocusOnTab: true
    Accessible.role: Accessible.CheckBox
    Accessible.name: name
    Accessible.checkable: true
    Accessible.checked: on
    Accessible.onToggleAction: root.toggled(!on)
    Keys.onSpacePressed: root.toggled(!on)
    Keys.onReturnPressed: root.toggled(!on)

    FocusRing { target: root; radius: 16 }
    Rectangle {
        anchors.fill: parent
        radius: 13
        color: root.on ? Theme.c.brand : Theme.c.sunk
        border.width: root.on ? 0 : 1
        border.color: Theme.c.faint
        Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
    }
    Rectangle {
        y: 4; height: 18
        x: root.on ? root.width - width - 4 : 4
        width: mouse.pressed ? 23 : 18
        radius: 9
        color: root.on ? Theme.c.overBrand : Theme.c.faint
        Behavior on x { enabled: Theme.motion; Spring {} }
        Behavior on width { NumberAnimation { duration: Theme.ms(140); easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
        Repeater {
            // In the soft theme the knob has two eyes: closed while it is off, open when it is on.
            model: Theme.c.plump ? 2 : 0
            Rectangle {
                required property int index
                width: root.on ? 3 : 4; height: root.on ? 4.4 : 1.4; radius: height / 2; antialiasing: true
                x: parent.width / 2 + (index ? 3.4 : -3.4) - width / 2 + (root.on ? 0.8 : -0.8); y: 9 - height / 2
                color: root.on ? Theme.c.brand : Theme.c.panel
                Behavior on height { enabled: Theme.motion; Spring { lively: true } }
            }
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.toggled(!root.on) }
}
