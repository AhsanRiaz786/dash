import QtQuick

// A dropdown. The list grows out of the button and one highlight glides between rows.
Item {
    id: root
    property var options: []          // [{ id, label, note }]
    property string value: ""
    property string name: ""
    property string placeholder: "Choose"
    readonly property var chosen: options.find(o => o.id === value)
    signal picked(string id)

    implicitWidth: 230
    implicitHeight: 40
    opacity: enabled ? 1 : 0.45
    activeFocusOnTab: true
    Accessible.role: Accessible.ComboBox
    Accessible.name: name + ": " + (chosen ? chosen.label : placeholder)
    Accessible.onPressAction: list.open()
    Keys.onSpacePressed: list.open()
    Keys.onReturnPressed: list.open()
    Keys.onDownPressed: list.open()

    FocusRing { target: root; radius: 14 }
    Rectangle {
        anchors.fill: parent
        radius: 11
        color: Qt.alpha(Theme.c.raised, Theme.c.glass ? 0.6 : 1)
        border { width: list.up ? 2 : 1; color: list.up ? Theme.c.brand : mouse.containsMouse ? Theme.c.faint : Theme.c.line }
        Txt {
            anchors { left: parent.left; leftMargin: 14; right: arrow.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            text: root.chosen ? root.chosen.label : root.value || root.placeholder
            wrapMode: Text.NoWrap; elide: Text.ElideRight
        }
        Icon {
            id: arrow
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
            name: "chevron-down"; size: 16; color: Theme.c.faint
            rotation: list.up ? 180 : 0
            Behavior on rotation { NumberAnimation { duration: Theme.ms(350); easing.type: Easing.OutBack } }
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: list.visible ? list.close() : list.open() }

    Drop {
        id: list
        y: root.height + 6
        width: Math.max(root.width, 220)
        height: Math.min(rows.contentHeight + 12, 332)
        padding: 6
        transformOrigin: Drop.Top
        onAboutToShow: { rows.currentIndex = Math.max(0, root.options.findIndex(o => o.id === root.value)); rows.forceActiveFocus() }
        contentItem: ListView {
            id: rows
            clip: true
            model: root.options
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationWraps: true
            highlightFollowsCurrentItem: false; highlight: RowGlow { rests: list.beat < 60 }
            Keys.onReturnPressed: { root.picked(root.options[currentIndex].id); list.close(); root.forceActiveFocus() }
            Keys.onSpacePressed: { root.picked(root.options[currentIndex].id); list.close(); root.forceActiveFocus() }
            delegate: Item {
                id: row
                required property var modelData
                required property int index
                width: rows.width
                height: words.implicitHeight + 20
                opacity: list.part(index); transform: Translate { y: list.drift(row.index) }
                Accessible.role: Accessible.ListItem
                Accessible.name: modelData.label
                Column {
                    id: words
                    anchors { left: parent.left; leftMargin: 14; right: tick.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                    Txt { width: parent.width; text: row.modelData.label; wrapMode: Text.NoWrap; elide: Text.ElideRight }
                    Txt { width: parent.width; visible: text !== ""; text: row.modelData.note ?? ""; kind: "small" }
                }
                Icon {
                    id: tick
                    anchors { right: parent.right; rightMargin: 11; verticalCenter: parent.verticalCenter }
                    name: "check"; size: 16; color: Theme.c.brand
                    opacity: row.modelData.id === root.value ? 1 : 0
                }
                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onEntered: rows.currentIndex = row.index
                    onClicked: { root.picked(row.modelData.id); list.close() }
                }
            }
        }
    }
}
