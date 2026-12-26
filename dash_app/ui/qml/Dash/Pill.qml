import QtQuick

// A chip that can be pressed, and can be on.
Item {
    id: root
    property string text: ""
    property string icon: ""
    property bool chosen: false
    property bool open: false            // something it opened is on the page
    property bool next: false            // it leads somewhere else
    property string hint: ""
    property var pal: Theme.c
    signal clicked()
    implicitWidth: line.implicitWidth + 32
    implicitHeight: 36
    activeFocusOnTab: true
    opacity: enabled || chosen ? 1 : 0.5
    scale: mouse.pressed ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
    Accessible.role: Accessible.RadioButton
    Accessible.name: text
    Accessible.checked: chosen
    Accessible.onPressAction: root.clicked()
    Keys.onSpacePressed: root.clicked()
    Keys.onReturnPressed: root.clicked()
    FocusRing { target: root; anchors.margins: -4; radius: 22; pal: root.pal }
    ChipFace { anchors.fill: parent; pal: root.pal; lit: mouse.containsMouse }
    Rectangle {
        // What is chosen is a raised tile with a rim in the accent colour. The full colour belongs to the main button.
        anchors.fill: parent; radius: height / 2
        color: root.pal.raised; border { width: 1.5; color: root.pal.brand }
        opacity: root.chosen ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
    }
    Rectangle { anchors.fill: parent; radius: height / 2; color: "transparent"; border { width: root.open ? 1 : 0; color: root.pal.brand } }
    Row {
        id: line
        anchors.centerIn: parent
        spacing: 8
        LiveIcon { visible: root.icon !== ""; name: root.icon; chosen: root.chosen; lively: mouse.containsMouse; size: 16; color: root.chosen ? root.pal.brand : root.pal.soft; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: root.text; kind: "label"; color: root.pal.ink; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
        LiveIcon { visible: root.next; name: "chevron-right"; size: 14; color: root.pal.faint; lively: mouse.containsMouse; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    Hint { text: root.hint; shown: mouse.containsMouse && !mouse.pressed; pal: root.pal }
}
