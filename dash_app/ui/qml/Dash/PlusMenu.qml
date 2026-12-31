import QtQuick

// Everything a question can take along, behind one button. The plus turns into a cross while it is open.
Item {
    id: root
    readonly property alias opened: menu.visible
    property bool below: false          // where the menu opens
    readonly property var all: [
        { id: "region", icon: "crop", label: "Part of the screen" },
        { id: "files", icon: "file-text", label: "Add documents" },
        { id: "notes", icon: "list-checks", label: "Take meeting notes", off: Live.on },
        { id: "secret", icon: "eye-off", label: Live.secret ? "End the unsaved chat" : "Chat without saving" }].filter(one => !one.off)
    function open() { menu.open() }
    function take(id) {
        menu.close()
        if (id === "region") { Next.did("region"); Desk.pick_area() }
        else if (id === "files") Window.window.open("documents")
        else if (id === "notes") consent.agree(() => { if (!Live.on) Live.toggle() })
        else Live.hide(!Live.secret)
    }
    implicitWidth: 36; implicitHeight: 36
    activeFocusOnTab: true
    Accessible.role: Accessible.ButtonMenu
    Accessible.name: "More for this question"
    Accessible.onPressAction: open()
    Keys.onSpacePressed: open()
    Keys.onReturnPressed: open()
    Keys.onUpPressed: open()
    scale: mouse.pressed ? 0.94 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
    NotesSwitch { id: consent; visible: false }
    FocusRing { target: root; anchors.margins: -4; radius: 22 }
    ChipFace { anchors.fill: parent; lit: mouse.containsMouse || menu.visible }
    Icon {
        anchors.centerIn: parent; name: "plus"; size: 17; color: Theme.c.ink
        rotation: menu.visible ? 45 : 0
        Behavior on rotation { NumberAnimation { duration: Theme.ms(350); easing { type: Easing.BezierSpline; bezierCurve: [0.27, 1.06, 0.18, 1, 1, 1] } } }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.visible ? menu.close() : root.open() }
    Hint { text: "Add something"; shown: mouse.containsMouse && !mouse.pressed && !menu.visible; y: -height - 7 }
    Drop {
        id: menu
        y: root.below ? root.height + 8 : -height - 8; width: 236; height: rows.contentHeight + 16
        transformOrigin: root.below ? Drop.TopLeft : Drop.BottomLeft
        onAboutToShow: rows.currentIndex = 0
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
                width: rows.width; height: 42
                Accessible.role: Accessible.MenuItem
                Accessible.name: modelData.label
                Accessible.onPressAction: root.take(modelData.id)
                LiveIcon { x: 12; anchors.verticalCenter: parent.verticalCenter; name: row.modelData.icon; size: 18; color: Theme.c.soft; second: Theme.c.warm; lively: rows.currentIndex === row.index }
                Txt { x: 42; width: parent.width - 52; anchors.verticalCenter: parent.verticalCenter; text: row.modelData.label; wrapMode: Text.NoWrap; elide: Text.ElideRight }
                MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: rows.currentIndex = row.index; onClicked: root.take(row.modelData.id) }
            }
        }
    }
}
