import QtQuick

// One line of text, with room for an icon, an error and a show/hide eye.
Item {
    id: root
    property alias text: input.text
    property alias input: input
    property string label: ""
    property string name: label || placeholder      // for screen readers
    property string placeholder: ""
    property string icon: ""
    property var hints: []             // examples that pass by while it is empty
    property int hint: 0
    Timer { running: root.hints.length > 1 && !input.text && root.visible && Theme.motion; interval: 2400; repeat: true; onTriggered: root.hint = (root.hint + 1) % root.hints.length }
    property string error: ""
    property bool secret: false
    property bool clearable: false
    property bool mono: false
    property bool shown: false
    signal accepted()
    signal edited()

    implicitHeight: box.height + (error ? note.height + 6 : 0) + (label ? caption.height + 7 : 0)
    implicitWidth: 260
    opacity: enabled ? 1 : 0.5

    Txt { id: caption; visible: root.label !== ""; text: root.label; kind: "label"; color: Theme.c.soft }
    Rectangle {
        id: box
        y: root.label ? caption.height + 7 : 0
        width: parent.width; height: 42; radius: 11
        color: Theme.c.raised
        border.width: input.activeFocus || root.error ? 2 : 1
        border.color: root.error ? Theme.c.bad : input.activeFocus ? Theme.c.brand : hover.hovered ? Theme.c.faint : Theme.rim
        Behavior on border.color { ColorAnimation { duration: Theme.ms(140) } }
        // A soft ring opens round a field that is in use.
        Rectangle {
            z: -1; anchors { fill: parent; margins: input.activeFocus ? -4 : 0 }
            radius: box.radius + 4; color: "transparent"
            border { width: 4; color: root.error ? Theme.c.bad : Theme.c.warm }
            opacity: input.activeFocus ? 0.2 : 0
            Behavior on anchors.margins { enabled: Theme.motion; Spring {} }
            Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        }
        Edge { radius: box.radius; active: !input.activeFocus }
        HoverHandler { id: hover; cursorShape: Qt.IBeamCursor }
        TapHandler { onTapped: input.forceActiveFocus() }
        LiveIcon {
            id: lead
            lively: hover.hovered || input.activeFocus
            visible: root.icon !== ""
            name: root.icon; size: 17; color: input.activeFocus ? Theme.c.brand : hover.hovered ? Theme.c.ink : Theme.c.faint
            Behavior on color { ColorAnimation { duration: Theme.ms(150) } }
            x: 13; anchors.verticalCenter: parent.verticalCenter
        }
        TextInput {
            id: input
            anchors { left: root.icon ? lead.right : parent.left; right: tail.left; verticalCenter: parent.verticalCenter; leftMargin: root.icon ? 9 : 14; rightMargin: 6 }
            clip: true
            color: Theme.c.ink
            selectionColor: Theme.c.brand
            selectedTextColor: Theme.c.overBrand
            selectByMouse: true
            activeFocusOnTab: true
            echoMode: root.secret && !root.shown ? TextInput.Password : TextInput.Normal
            passwordCharacter: "•"
            font.family: root.mono || root.secret ? Theme.mono : Theme.text
            font.pixelSize: root.mono || root.secret ? 13 : 14
            font.letterSpacing: root.mono || root.secret ? 0 : Theme.air
            Accessible.name: root.name
            Accessible.description: root.error || (root.secret ? root.placeholder : "")     // Windows keeps the name of a hidden field to itself
            onAccepted: root.accepted()
            onTextEdited: root.edited()
            Row {
                anchors.verticalCenter: parent.verticalCenter
                visible: !input.text; spacing: 4
                Txt { text: root.placeholder; color: Theme.c.faint; wrapMode: Text.NoWrap }
                Txt {
                    id: example
                    property string next: root.hints.length ? "“" + root.hints[root.hint % root.hints.length] + "”" : ""
                    visible: next !== ""; color: Theme.c.faint; wrapMode: Text.NoWrap
                    transform: Translate { id: lift }
                    Component.onCompleted: text = next
                    onNextChanged: if (Theme.motion && root.visible) pass.restart(); else text = next
                    SequentialAnimation {
                        id: pass
                        ParallelAnimation { NumberAnimation { target: example; property: "opacity"; to: 0; duration: 140 } NumberAnimation { target: lift; property: "y"; to: -9; duration: 140 } }
                        ScriptAction { script: { example.text = example.next; lift.y = 11 } }
                        ParallelAnimation { NumberAnimation { target: example; property: "opacity"; to: 1; duration: 220 } NumberAnimation { target: lift; property: "y"; to: 0; duration: 380; easing.type: Easing.OutBack } }
                    }
                }
            }
        }
        Row {
            id: tail
            anchors { right: parent.right; rightMargin: 5; verticalCenter: parent.verticalCenter }
            IconPush {
                visible: root.secret && input.text !== ""
                icon: root.shown ? "eye-off" : "eye"; hint: root.shown ? "Hide the key" : "Show the key"
                size: 32; onClicked: root.shown = !root.shown
            }
            IconPush {
                visible: root.clearable && input.text !== ""
                icon: "x"; hint: "Clear"; size: 32; iconSize: 15
                onClicked: { input.clear(); root.edited(); input.forceActiveFocus() }
            }
        }
    }
    Even {
        id: note
        visible: root.error !== ""
        anchors { top: box.bottom; topMargin: 6; left: parent.left; right: parent.right }
        text: root.error; kind: "small"; color: Theme.c.bad
    }
}
