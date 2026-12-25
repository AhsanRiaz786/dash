import QtQuick

// A small filter that can be on.
Item {
    id: root
    property string text: ""
    property string icon: ""
    property bool chosen: false
    property bool open: false            // something it opened is on the page
    signal clicked()
    implicitWidth: line.implicitWidth + 26
    implicitHeight: 34
    activeFocusOnTab: true
    scale: mouse.pressed ? 0.95 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(200); easing.type: Easing.OutBack } }
    Accessible.role: Accessible.RadioButton
    Accessible.name: text
    Accessible.checked: chosen
    Accessible.onPressAction: root.clicked()
    Keys.onSpacePressed: root.clicked()
    Keys.onReturnPressed: root.clicked()
    FocusRing { target: root; radius: 20 }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: root.chosen ? Theme.c.brand : root.open ? Theme.c.tint : mouse.containsMouse ? Theme.c.raised : Theme.c.panel
        border { width: root.chosen ? 0 : 1; color: root.open ? Theme.c.brand : mouse.containsMouse ? Theme.c.faint : Theme.c.line }
        Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
    }
    Row {
        id: line
        anchors.centerIn: parent
        spacing: 7
        LiveIcon { visible: root.icon !== ""; name: root.icon; chosen: root.chosen; lively: mouse.containsMouse; size: 15; color: root.chosen ? Theme.c.overBrand : Theme.c.faint; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: root.text; kind: "label"; font.pixelSize: 13; color: root.chosen ? Theme.c.overBrand : Theme.c.soft; wrapMode: Text.NoWrap }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
}
