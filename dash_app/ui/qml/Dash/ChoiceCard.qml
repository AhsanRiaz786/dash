import QtQuick

// A large choice: icon, title, one line of help and a tick that draws itself.
Item {
    id: root
    property string icon: ""
    property string maker: ""
    readonly property bool marked: icon !== "" || maker !== ""
    property string title: ""
    property string note: ""
    property string tag: ""
    property bool chosen: false
    property bool runs: false          // does something at once instead of being a choice
    signal picked()

    implicitHeight: words.implicitHeight + 32
    implicitWidth: 240
    opacity: enabled ? 1 : 0.5
    activeFocusOnTab: true
    scale: mouse.pressed ? 0.98 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }
    Accessible.role: runs ? Accessible.Button : Accessible.RadioButton
    Accessible.name: title
    Accessible.description: note
    Accessible.checked: chosen
    Accessible.onPressAction: root.picked()
    Keys.onSpacePressed: root.picked()
    Keys.onReturnPressed: root.picked()

    FocusRing { target: root; radius: Theme.radius + 3 }
    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: root.chosen ? Theme.c.raised : mouse.containsMouse ? Theme.c.raised : Theme.c.panel
        border { width: root.chosen ? 2 : 1; color: root.chosen ? Theme.c.brand : mouse.containsMouse ? Theme.c.faint : Theme.c.line }
        Behavior on color { ColorAnimation { duration: Theme.ms(150) } }
    }
    Edge { }
    Chip { id: chip; x: 16; y: 16; name: root.icon; on: root.chosen; maker: root.maker; visible: root.marked }
    Column {
        id: words
        anchors { left: root.marked ? chip.right : parent.left; leftMargin: root.marked ? 12 : 16; right: tick.left; rightMargin: 10 }
        y: 16
        spacing: 3
        Row {
            spacing: 8; height: 20
            Txt { text: root.title; kind: "strong"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            Tag { visible: root.tag !== ""; text: root.tag; anchors.verticalCenter: parent.verticalCenter }
        }
        Txt { width: parent.width; text: root.note; kind: "small"; visible: root.note !== "" }
    }
    Rectangle {
        id: tick
        anchors { right: parent.right; rightMargin: 14; top: parent.top; topMargin: 15 }
        width: 20; height: 20; radius: 10
        color: root.chosen ? Theme.c.brand : "transparent"
        border { width: root.chosen || root.runs ? 0 : 1.5; color: Theme.c.faint }
        LiveIcon { anchors.centerIn: parent; visible: root.runs && !root.chosen; name: "play"; size: 16; color: Theme.c.brand; lively: mouse.containsMouse }
        Icon {
            anchors.centerIn: parent
            name: "check"; size: 13; color: Theme.c.overBrand
            scale: root.chosen ? 1 : 0
            Behavior on scale { enabled: Theme.motion; SpringAnimation { spring: 5; damping: 0.3; mass: 0.7 } }
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.picked() }
}
