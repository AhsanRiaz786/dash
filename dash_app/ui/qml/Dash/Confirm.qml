import QtQuick
import QtQuick.Templates as T

// Asks before something that cannot be undone.
T.Popup {
    id: root
    property string title: ""
    property string note: ""
    property string action: ""
    property string icon: "trash-2"
    property var then: null
    function ask(title, note, action, then, icon) {
        root.title = title; root.note = note; root.action = action; root.then = then; root.icon = icon || "trash-2"; open()
    }
    parent: T.Overlay.overlay
    anchors.centerIn: parent
    width: 408
    implicitHeight: contentHeight + topPadding + bottomPadding
    modal: true
    focus: true
    padding: 24
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside
    onOpened: keep.forceActiveFocus()
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(140) }
        NumberAnimation { property: "scale"; from: 0.94; to: 1; duration: Theme.ms(280); easing.type: Easing.OutBack; easing.overshoot: 1.2 }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(170); easing.type: Easing.OutCubic }
        NumberAnimation { property: "scale"; to: 0.97; duration: Theme.ms(170); easing.type: Easing.OutCubic }
    }
    T.Overlay.modal: Rectangle { color: "#8C0D0A09"; Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } } }
    background: Lifted { radius: 20 }
    contentItem: Column {
        spacing: 8
        Accessible.role: Accessible.Dialog
        Accessible.name: root.title
        Txt { width: parent.width; text: root.title; kind: "title"; font.pixelSize: 21 }
        Txt { width: parent.width; text: root.note; color: Theme.c.soft }
        Item { width: 1; height: 8 }
        Row {
            spacing: 13
            Push { text: root.action; kind: "bad"; icon: root.icon; onClicked: { root.close(); root.then() } }
            Push { id: keep; text: "Cancel"; icon: "x"; onClicked: root.close() }
        }
    }
}
