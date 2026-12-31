import QtQuick

// What an answer rests on: everything, the meetings or the documents. The list grows out of the button.
Item {
    id: root
    readonly property alias opened: menu.visible
    property bool below: false
    readonly property var all: [
        { id: "all", icon: "folder", label: "Everything" },
        { id: "meetings", icon: "list-checks", label: "Meetings" },
        { id: "documents", icon: "file-text", label: "Documents" }]
    readonly property bool one: Live.scope.kind === "meeting"
    readonly property var now: all.find(row => row.id === Live.scope.kind) ?? { id: "meeting", icon: "list-checks", label: "This meeting" }
    function open() { menu.open() }
    function take(id) { menu.close(); Live.about(id) }
    implicitWidth: line.implicitWidth + 26; implicitHeight: 36
    Behavior on implicitWidth { enabled: Theme.motion; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    activeFocusOnTab: true
    Accessible.role: Accessible.ComboBox
    Accessible.name: "Answer from: " + now.label
    Accessible.onPressAction: open()
    Keys.onSpacePressed: open()
    Keys.onReturnPressed: open()
    Keys.onUpPressed: open()
    Keys.onDownPressed: open()
    scale: mouse.pressed ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
    FocusRing { target: root; anchors.margins: -4; radius: 22 }
    ChipFace { anchors.fill: parent; lit: mouse.containsMouse || menu.visible }
    Row {
        id: line
        x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        LiveIcon { name: root.now.icon; size: 16; color: Theme.c.soft; lively: mouse.containsMouse; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: root.now.label; kind: "label"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
        Icon { name: "chevron-down"; size: 14; color: Theme.c.faint; rotation: menu.visible ? 180 : 0; anchors.verticalCenter: parent.verticalCenter; Behavior on rotation { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } } }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.visible ? menu.close() : root.open() }
    Hint { text: "What Dash looks at"; shown: mouse.containsMouse && !mouse.pressed && !menu.visible; y: -height - 7 }
    Drop {
        id: menu
        y: root.below ? root.height + 8 : -height - 8; width: 210; height: rows.contentHeight + 16
        transformOrigin: root.below ? Drop.TopLeft : Drop.BottomLeft
        onAboutToShow: rows.currentIndex = Math.max(0, root.all.findIndex(row => row.id === root.now.id))
        contentItem: ListView {
            id: rows
            focus: true; model: root.all; boundsBehavior: Flickable.StopAtBounds; keyNavigationWraps: true
            highlightMoveDuration: Theme.ms(170); highlightResizeDuration: 0
            highlight: Rectangle { radius: 14; color: Theme.c.ink; opacity: 0.07 }
            Keys.onReturnPressed: root.take(root.all[currentIndex].id)
            Keys.onSpacePressed: root.take(root.all[currentIndex].id)
            delegate: Item {
                id: row
                required property var modelData
                required property int index
                readonly property bool on: modelData.id === root.now.id
                width: rows.width; height: 42
                Accessible.role: Accessible.MenuItem
                Accessible.name: modelData.label + (on ? ", in use" : "")
                Accessible.onPressAction: root.take(modelData.id)
                LiveIcon { x: 12; anchors.verticalCenter: parent.verticalCenter; name: row.modelData.icon; size: 18; color: Theme.c.soft; second: Theme.c.warm; lively: rows.currentIndex === row.index }
                Txt { x: 42; width: parent.width - 80; anchors.verticalCenter: parent.verticalCenter; text: row.modelData.label; wrapMode: Text.NoWrap; elide: Text.ElideRight }
                Tick { on: row.on; visible: row.on; size: 18; anchors { right: parent.right; rightMargin: 11; verticalCenter: parent.verticalCenter } }
                MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: rows.currentIndex = row.index; onClicked: root.take(row.modelData.id) }
            }
        }
    }
}
