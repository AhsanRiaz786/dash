import QtQuick
import QtQuick.Templates as T

// Asks before something that cannot be undone, or that others should know about.
T.Popup {
    id: root
    property string title: ""
    property string note: ""
    property string action: ""
    property string icon: "trash-2"
    property string stay: "Cancel"       // the safe way out, in words that cannot mean the other one
    property var then: null
    property bool gentle: false          // nothing is lost
    function ask(title, note, action, then, icon, keep, gentle) {
        root.gentle = !!gentle; root.stay = keep || "Cancel"; root.title = title; root.note = note; root.action = action; root.then = then; root.icon = icon || "trash-2"; open()
    }
    parent: T.Overlay.overlay
    anchors.centerIn: parent
    width: 408
    implicitHeight: contentHeight + topPadding + bottomPadding
    modal: true
    focus: true
    padding: 0
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside
    onOpened: keep.forceActiveFocus()
    onAboutToShow: if (Theme.motion) pop.restart()
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(150) }
        NumberAnimation { property: "scale"; from: 0.86; to: 1; duration: Theme.ms(420); easing.type: Easing.OutBack; easing.overshoot: 1.3 }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(180); easing.type: Easing.InOutQuad }
        NumberAnimation { property: "scale"; to: 0.9; duration: Theme.ms(180); easing.type: Easing.InOutQuad }
    }
    T.Overlay.modal: Rectangle { color: "#8C0D0A09"; Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } } }
    background: Lifted { radius: 20 }
    contentItem: Column {
        Accessible.role: Accessible.Dialog
        Accessible.name: root.title
        Item {
            width: parent.width; height: words.height + 46
            Rectangle {
                id: sign
                x: 22; y: 24; width: 38; height: 38; radius: 12
                color: root.gentle ? Theme.c.tint : Theme.c.badTint
                SequentialAnimation {
                    id: pop
                    PropertyAction { target: sign; property: "scale"; value: 0.4 }
                    PauseAnimation { duration: 110 }
                    NumberAnimation { target: sign; property: "scale"; to: 1; duration: 460; easing { type: Easing.OutBack; overshoot: 2.6 } }
                }
                Icon { anchors.centerIn: parent; name: root.icon; size: 19; color: root.gentle ? Theme.c.brand : Theme.c.bad }
            }
            Column {
                id: words
                x: 74; y: 22; width: parent.width - 98; spacing: 7
                Txt { width: parent.width; text: root.title; kind: "title"; font.pixelSize: 20 }
                Txt { width: parent.width; text: root.note; color: Theme.c.soft }
            }
        }
        // What to press stands on its own strip, the safe way out first.
        Rectangle {
            width: parent.width; height: 70
            color: Theme.c.tray
            bottomLeftRadius: 19; bottomRightRadius: 19
            Rectangle { width: parent.width; height: 1; color: Theme.c.line }
            Row {
                anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                spacing: 10
                Push { id: keep; text: root.stay; icon: root.icon === "x" ? "check" : "x"; onClicked: root.close() }
                Push { text: root.action; kind: root.gentle ? "main" : "bad"; icon: root.icon; onClicked: { root.close(); root.then() } }
            }
        }
    }
}
