import QtQuick

// Something the person may want to do next. The cross that shows under the pointer sends it away for a week.
Item {
    id: root
    property var idea
    property string note: idea.note
    default property alias inside: extra.data      // buttons of its own, in place of the note
    readonly property bool lit: mouse.containsMouse || away.hovered || activeFocus
    signal chosen()
    signal sent()

    implicitHeight: 46
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: idea.title
    Accessible.description: note
    Accessible.onPressAction: chosen()
    Keys.onReturnPressed: chosen()
    Keys.onSpacePressed: chosen()
    Keys.onDeletePressed: sent()
    scale: mouse.pressed ? 0.985 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }

    FocusRing { target: root; radius: 17 }
    Rectangle {
        anchors.fill: parent; radius: 15; color: Theme.c.ink
        opacity: root.lit ? 0.06 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
    }
    LiveIcon { x: 16; anchors.verticalCenter: parent.verticalCenter; name: root.idea.icon; size: 19; color: Theme.c.soft; second: Theme.c.warm; lively: root.lit }
    Txt {
        x: 48; width: right.x - x - 12; anchors.verticalCenter: parent.verticalCenter
        text: root.idea.title; kind: "strong"; font.weight: Font.Medium; wrapMode: Text.NoWrap; elide: Text.ElideRight
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.chosen() }
    Row {
        id: right
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 8
        Txt { text: root.note; visible: text !== ""; kind: "small"; color: Theme.c.faint; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
        Row { id: extra; spacing: 6; anchors.verticalCenter: parent.verticalCenter }
        Item {
            width: 30; height: 30; anchors.verticalCenter: parent.verticalCenter
            HoverHandler { id: away }
            IconPush { id: cross; size: 30; iconSize: 13; icon: "x"; hint: "Not now"; opacity: root.lit || activeFocus ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } } onClicked: root.sent() }
        }
    }
}
