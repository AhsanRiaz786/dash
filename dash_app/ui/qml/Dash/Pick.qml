import QtQuick
import QtQuick.Templates as T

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
        border { width: list.opened ? 2 : 1; color: list.opened ? Theme.c.brand : mouse.containsMouse ? Theme.c.faint : Theme.c.line }
        Txt {
            anchors { left: parent.left; leftMargin: 14; right: arrow.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            text: root.chosen ? root.chosen.label : root.value || root.placeholder
            wrapMode: Text.NoWrap; elide: Text.ElideRight
        }
        Icon {
            id: arrow
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
            name: "chevron-down"; size: 16; color: Theme.c.faint
            rotation: list.opened ? 180 : 0
            Behavior on rotation { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } }
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: list.opened ? list.close() : list.open() }

    T.Popup {
        id: list
        y: root.height + 6
        width: Math.max(root.width, 220)
        height: Math.min(rows.contentHeight + 12, 292)
        margins: 10
        padding: 6
        focus: true
        closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
        transformOrigin: T.Popup.Top
        onOpened: { rows.currentIndex = Math.max(0, root.options.findIndex(o => o.id === root.value)); rows.forceActiveFocus() }
        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(110) }
            NumberAnimation { property: "scale"; from: 0.94; to: 1; duration: Theme.ms(240); easing.type: Easing.OutBack; easing.overshoot: 1.1 }
        }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(100) } }
        background: Lifted { radius: 14 }
        contentItem: ListView {
            id: rows
            clip: true
            model: root.options
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationWraps: true
            highlightMoveDuration: Theme.ms(170)
            highlightResizeDuration: 0
            highlight: Rectangle { radius: 9; color: Theme.c.ink; opacity: 0.07 }
            Keys.onReturnPressed: { root.picked(root.options[currentIndex].id); list.close(); root.forceActiveFocus() }
            Keys.onSpacePressed: { root.picked(root.options[currentIndex].id); list.close(); root.forceActiveFocus() }
            delegate: Item {
                id: row
                required property var modelData
                required property int index
                width: rows.width
                height: words.implicitHeight + 16
                Accessible.role: Accessible.ListItem
                Accessible.name: modelData.label
                Column {
                    id: words
                    anchors { left: parent.left; leftMargin: 11; right: tick.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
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
