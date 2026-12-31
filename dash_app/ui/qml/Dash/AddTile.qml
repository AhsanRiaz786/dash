import QtQuick

// Something that can be added: its mark, its name and a plus that turns when the pointer comes near.
Item {
    id: root
    property string maker: ""
    property string title: ""
    property string note: ""
    property string hint: ""
    signal picked()
    implicitWidth: 180; implicitHeight: 56
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: "Add " + title + (note ? ", " + note : "")
    Accessible.description: hint
    Accessible.onPressAction: picked()
    Keys.onSpacePressed: picked()
    Keys.onReturnPressed: picked()
    scale: mouse.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }
    FocusRing { target: root; radius: Theme.radius + 3 }
    Rectangle {
        anchors.fill: parent; radius: Theme.radius
        color: Theme.c.glass ? "transparent" : mouse.containsMouse ? Theme.c.raised : Theme.c.panel
        border { width: Theme.c.glass ? 0 : 1; color: mouse.containsMouse ? Theme.c.faint : Theme.c.line }
        Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
    }
    Glass { radius: Theme.radius; color: Theme.c.raised; much: mouse.containsMouse ? 0.5 : 0.66; lens: 14; Behavior on much { NumberAnimation { duration: Theme.ms(200) } } }
    Edge { }
    Chip { id: chip; x: 13; anchors.verticalCenter: parent.verticalCenter; maker: root.maker; name: "plug"; lively: mouse.containsMouse }
    Column {
        anchors { left: chip.right; leftMargin: 11; right: plus.left; rightMargin: 6; verticalCenter: parent.verticalCenter }
        Txt { width: parent.width; text: root.title; kind: "strong"; wrapMode: Text.NoWrap; elide: Text.ElideRight }
        Txt { visible: text !== ""; text: root.note; kind: "small" }
    }
    Icon { id: plus; name: "plus"; size: 16; color: mouse.containsMouse ? Theme.c.ink : Theme.c.faint; anchors { right: parent.right; rightMargin: 13; verticalCenter: parent.verticalCenter } rotation: mouse.containsMouse && Theme.motion ? 90 : 0; Behavior on rotation { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutBack } } }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.picked() }
    Hint { text: root.hint; shown: mouse.containsMouse && !mouse.pressed }
}
