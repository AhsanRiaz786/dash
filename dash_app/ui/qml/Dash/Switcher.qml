import QtQuick
import QtQuick.Templates as T

// Who answers, and with which model. The list grows out of the button, right where a question is typed.
Item {
    id: root
    readonly property string who: Prefs.v.provider
    readonly property string model: { Prefs.v[who === "gemini" ? "gemini_fast_model" : who + "_model"]; return Accounts.model(who) }
    readonly property var names: Words.brief
    readonly property alias opened: menu.opened
    property bool again: false           // it was opened because an answer failed, so the question goes out once more
    function open() { Accounts.look_up(who); menu.open() }
    // Asked for from somewhere else, such as a failed answer.
    readonly property bool called: visible && (Window.window?.switching ?? false)
    onCalledChanged: if (called) Qt.callLater(answer)
    Component.onCompleted: if (called) Qt.callLater(answer)
    function answer() { if (!called) return; Window.window.switching = false; again = Live.turn?.status === "failed"; open() }
    visible: Accounts.ready
    implicitWidth: Math.min(line.implicitWidth + 26, 250)
    implicitHeight: 36
    Behavior on implicitWidth { enabled: Theme.motion; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    activeFocusOnTab: true
    Accessible.role: Accessible.ComboBox
    Accessible.name: "Who answers: " + names[who] + ", " + Accounts.called(who, model)
    Accessible.onPressAction: open()
    Keys.onSpacePressed: open()
    Keys.onReturnPressed: open()
    Keys.onUpPressed: open()
    scale: mouse.pressed ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
    FocusRing { target: root; anchors.margins: -4; radius: 22 }
    ChipFace { anchors.fill: parent; lit: mouse.containsMouse || menu.opened }
    Row {
        id: line
        x: 9; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        Chip { width: 20; height: 20; maker: root.who === "other" ? "" : root.who; name: "plug"; lively: mouse.containsMouse; anchors.verticalCenter: parent.verticalCenter }
        Txt { id: said; width: Math.min(implicitWidth, 172); text: Accounts.called(root.who, root.model) || root.names[root.who]; kind: "label"; wrapMode: Text.NoWrap; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
            onTextChanged: if (Theme.motion) fresh.restart()
            NumberAnimation { id: fresh; target: said; property: "opacity"; from: 0; to: 1; duration: 260 } }
        Icon { name: "chevron-down"; size: 14; color: Theme.c.faint; rotation: menu.opened ? 180 : 0; anchors.verticalCenter: parent.verticalCenter; Behavior on rotation { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } } }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.opened ? menu.close() : root.open() }
    Hint { text: "Choose who answers"; shown: mouse.containsMouse && !mouse.pressed && !menu.opened; y: -height - 7 }

    T.Popup {
        id: menu
        readonly property var able: Accounts.able
        readonly property var found: { Accounts.models; Prefs.v[root.who + "_model"]; return opened || visible ? Accounts.choices(root.who) : [] }
        x: root.width - width; y: -height - 8
        width: 330
        height: body.implicitHeight + 12
        margins: 10; padding: 6
        focus: true
        closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
        transformOrigin: T.Popup.BottomRight
        onClosed: root.again = false
        onOpened: { rows.currentIndex = 0; rows.forceActiveFocus() }
        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(110) }
            NumberAnimation { property: "scale"; from: 0.86; to: 1; duration: Theme.ms(300); easing.type: Easing.OutBack; easing.overshoot: 1.2 }
        }
        exit: Transition {
            NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) }
            NumberAnimation { property: "scale"; to: 0.94; duration: Theme.ms(120) }
        }
        background: Lifted { radius: 18 }
        contentItem: Column {
            id: body
            spacing: 6
            // Who answers: the mark of each, and the name of the one in use.
            Flow {
                id: tabs
                visible: menu.able.length > 1
                width: menu.width - 12; spacing: 4
                Repeater {
                    model: menu.able
                    Item {
                        id: tab
                        required property string modelData
                        readonly property bool on: modelData === root.who
                        function take() { Accounts.use(modelData, ""); Accounts.look_up(modelData); rows.currentIndex = 0 }
                        width: on ? name.implicitWidth + 48 : 40; height: 36
                        Behavior on width { enabled: Theme.motion; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                        activeFocusOnTab: true
                        Accessible.role: Accessible.PageTab
                        Accessible.name: root.names[modelData]
                        Accessible.selected: on
                        Accessible.onPressAction: take()
                        Keys.onSpacePressed: take()
                        Keys.onReturnPressed: take()
                        scale: over.pressed ? 0.94 : 1
                        Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
                        FocusRing { target: tab; radius: 13 }
                        Rectangle { anchors.fill: parent; radius: 11; color: tab.on ? Theme.c.picked : Theme.c.ink; opacity: tab.on ? 1 : over.containsMouse ? 0.08 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
                        Chip { x: 9; width: 22; height: 22; anchors.verticalCenter: parent.verticalCenter; maker: tab.modelData === "other" ? "" : tab.modelData; name: "plug"; lively: over.containsMouse }
                        Txt { id: name; x: 38; anchors.verticalCenter: parent.verticalCenter; text: root.names[tab.modelData]; kind: "label"; color: Theme.c.pickedInk; wrapMode: Text.NoWrap; opacity: tab.on ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } } }
                        MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tab.take() }
                        Hint { text: root.names[tab.modelData]; shown: over.containsMouse && !tab.on; y: -height - 7 }
                    }
                }
            }
            ListView {
                id: rows
                width: parent.width; height: Math.min(contentHeight, 246)
                Behavior on height { enabled: Theme.motion && menu.opened; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                clip: true; boundsBehavior: Flickable.StopAtBounds; keyNavigationWraps: true
                model: menu.found
                highlightMoveDuration: Theme.ms(170); highlightResizeDuration: 0
                highlight: Rectangle { radius: 11; color: Theme.c.ink; opacity: 0.07 }
                function take(one) { const ask = root.again; Accounts.use(root.who, one.id); menu.close(); root.forceActiveFocus(); if (ask) Live.again() }
                Keys.onReturnPressed: take(menu.found[currentIndex])
                Keys.onSpacePressed: take(menu.found[currentIndex])
                delegate: Item {
                    id: row
                    required property var modelData
                    required property int index
                    readonly property bool on: modelData.id === root.model
                    width: rows.width; height: 38
                    Accessible.role: Accessible.ListItem
                    Accessible.name: modelData.label + (modelData.note ? ", " + modelData.note : "") + (on ? ", in use" : "")
                    Accessible.onPressAction: rows.take(modelData)
                    Txt { id: note; visible: !row.on; anchors { right: parent.right; rightMargin: 13; verticalCenter: parent.verticalCenter } text: row.modelData.note; kind: "small"; wrapMode: Text.NoWrap }
                    Txt { anchors { left: parent.left; leftMargin: 12; right: row.on ? tick.left : note.left; rightMargin: 8; verticalCenter: parent.verticalCenter } text: row.modelData.label; wrapMode: Text.NoWrap; elide: Text.ElideRight; font.weight: row.on ? Font.DemiBold : Font.Normal }
                    Tick { id: tick; on: row.on; visible: row.on; size: 18; anchors { right: parent.right; rightMargin: 11; verticalCenter: parent.verticalCenter } }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: rows.currentIndex = row.index; onClicked: rows.take(row.modelData) }
                }
            }
            Rectangle { x: 8; width: parent.width - 16; height: 1; color: Theme.c.line }
            Push { small: true; kind: "ghost"; icon: "plus"; text: "Add another"; onClicked: { menu.close(); Window.window.open("settings.accounts") } }
        }
    }
}
