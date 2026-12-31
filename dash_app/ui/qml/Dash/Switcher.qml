import QtQuick
import QtQuick.Templates as T

// Who answers, and with which model. The list grows out of the button, right where a question is typed.
Item {
    id: root
    readonly property string who: Prefs.v.provider
    readonly property string model: Prefs.v[(who === "gemini" ? "gemini.fast_model" : who + ".model").replace(".", "_")] ?? ""
    readonly property var names: ({ groq: "Groq", gemini: "Gemini", ollama: "Ollama", other: "Your server" })
    readonly property alias opened: menu.opened
    // "openai/gpt-oss-120b" is known as "gpt-oss-120b", and a long name keeps its beginning.
    function called(id) { return id.split("/").pop().replace(/:latest$/, "") }
    function open() { Accounts.look_up(who); menu.open() }
    visible: Accounts.ready
    implicitWidth: Math.min(line.implicitWidth + 26, 250)
    implicitHeight: 36
    Behavior on implicitWidth { enabled: Theme.motion; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
    activeFocusOnTab: true
    Accessible.role: Accessible.ComboBox
    Accessible.name: "Who answers: " + names[who] + ", " + called(model)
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
        Txt { id: said; width: Math.min(implicitWidth, 172); text: root.called(root.model) || root.names[root.who]; kind: "label"; wrapMode: Text.NoWrap; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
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
        width: Math.max(310, tabs.visible ? tabs.implicitWidth + 12 : 0)
        height: body.implicitHeight + 12
        margins: 10; padding: 6
        focus: true
        closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
        transformOrigin: T.Popup.BottomRight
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
            Segments {
                id: tabs
                visible: menu.able.length > 1
                small: true; name: "Who answers"; value: root.who
                options: menu.able.map(id => ({ id: id, label: root.names[id], maker: id === "other" ? "" : id, icon: id === "other" ? "plug" : "" }))
                onPicked: id => { Accounts.use(id, ""); Accounts.look_up(id); rows.currentIndex = 0 }
            }
            ListView {
                id: rows
                width: parent.width; height: Math.min(contentHeight, 246)
                Behavior on height { enabled: Theme.motion && menu.opened; NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                clip: true; boundsBehavior: Flickable.StopAtBounds; keyNavigationWraps: true
                model: menu.found
                highlightMoveDuration: Theme.ms(170); highlightResizeDuration: 0
                highlight: Rectangle { radius: 11; color: Theme.c.ink; opacity: 0.07 }
                function take(id) { Accounts.use(root.who, id); menu.close(); root.forceActiveFocus() }
                Keys.onReturnPressed: take(menu.found[currentIndex])
                Keys.onSpacePressed: take(menu.found[currentIndex])
                delegate: Item {
                    id: row
                    required property string modelData
                    required property int index
                    readonly property bool on: modelData === root.model
                    width: rows.width; height: 38
                    Accessible.role: Accessible.ListItem
                    Accessible.name: modelData + (on ? ", in use" : "")
                    Accessible.onPressAction: rows.take(modelData)
                    Txt { anchors { left: parent.left; leftMargin: 12; right: tick.left; rightMargin: 8; verticalCenter: parent.verticalCenter } text: root.called(row.modelData); wrapMode: Text.NoWrap; elide: Text.ElideRight; font.weight: row.on ? Font.DemiBold : Font.Normal }
                    Tick { id: tick; on: row.on; visible: row.on; size: 18; anchors { right: parent.right; rightMargin: 11; verticalCenter: parent.verticalCenter } }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: rows.currentIndex = row.index; onClicked: rows.take(row.modelData) }
                }
            }
            Rectangle { x: 8; width: parent.width - 16; height: 1; color: Theme.c.line }
            Push { small: true; kind: "ghost"; icon: "plus"; text: "Add another"; onClicked: { menu.close(); Window.window.open("settings.accounts") } }
        }
    }
}
