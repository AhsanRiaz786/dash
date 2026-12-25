import QtQuick
import QtQuick.Templates as T

// Opens the feedback page in the browser. The menu grows out of the button.
Item {
    id: root
    property var pal: Theme.c
    property bool narrow: false
    property bool shown: true
    readonly property alias opened: menu.opened
    readonly property var kinds: [["problem", "Report a problem", "bug"], ["idea", "Suggest an idea", "lightbulb"], ["review", "Leave a review", "star"]]
    function choose(kind) { menu.close(); Window.window.feedback(kind) }
    onShownChanged: if (!shown) menu.close()

    implicitHeight: 40
    opacity: shown ? 1 : 0
    visible: opacity > 0
    enabled: shown
    Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
    scale: mouse.pressed ? 0.97 : 1
    Behavior on scale { enabled: Theme.motion; NumberAnimation { duration: mouse.pressed ? 80 : 300; easing.type: Easing.OutBack } }
    activeFocusOnTab: true
    Accessible.role: Accessible.ButtonMenu
    Accessible.name: "Feedback"
    Accessible.onPressAction: menu.open()
    Keys.onReturnPressed: menu.open()
    Keys.onSpacePressed: menu.open()

    FocusRing { target: root; radius: root.pal.plump ? 23 : 14; pal: root.pal }
    Rectangle {
        anchors.fill: parent; radius: root.pal.plump ? height / 2 : 12
        color: mouse.containsMouse || menu.opened ? Qt.tint(root.pal.tint, Qt.alpha(root.pal.warm, 0.16)) : root.pal.tint
        border { width: 1; color: Qt.alpha(root.pal.warm, menu.opened ? 0.7 : 0.32) }
        Behavior on color { ColorAnimation { duration: Theme.ms(160) } }
    }
    Row {
        anchors.centerIn: parent; spacing: 9
        LiveIcon { name: "megaphone"; size: 18; color: root.pal.warmInk; chosen: menu.opened; lively: mouse.containsMouse || menu.opened; anchors.verticalCenter: parent.verticalCenter }
        Txt { visible: !root.narrow; text: "Feedback"; kind: "strong"; color: root.pal.warmInk; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.opened ? menu.close() : menu.open() }
    Hint { text: root.narrow ? "Feedback" : ""; shown: mouse.containsMouse && !menu.opened; x: root.width + 8; y: 4 }

    T.Popup {
        id: menu
        y: -height - 8
        width: 246; height: list.height + tells.implicitHeight + 32
        margins: 10; padding: 6
        focus: true
        closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
        transformOrigin: T.Popup.BottomLeft
        onOpened: { list.currentIndex = 0; list.forceActiveFocus() }
        onAboutToShow: byMouse = true
        onClosed: if (root.shown) { if (byMouse) Window.window.lastPress = Date.now(); root.forceActiveFocus() }
        property bool byMouse: true      // then no focus frame is left behind
        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(110) }
            NumberAnimation { property: "scale"; from: 0.8; to: 1; duration: Theme.ms(300); easing.type: Easing.OutBack; easing.overshoot: 1.3 }
        }
        exit: Transition {
            NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) }
            NumberAnimation { property: "scale"; to: 0.92; duration: Theme.ms(120) }
        }
        background: Lifted { radius: 16; pal: root.pal }
        contentItem: Item {
            ListView {
                id: list
                width: parent.width; height: root.kinds.length * 40
                model: root.kinds
                interactive: false; keyNavigationWraps: true
                Keys.onPressed: event => { menu.byMouse = false; event.accepted = false }
                highlightMoveDuration: Theme.ms(170); highlightResizeDuration: 0
                highlight: Rectangle { radius: 10; color: root.pal.ink; opacity: 0.07 }
                Keys.onReturnPressed: root.choose(root.kinds[currentIndex][0])
                Keys.onSpacePressed: root.choose(root.kinds[currentIndex][0])
                delegate: Item {
                    id: row
                    required property var modelData
                    required property int index
                    width: list.width; height: 40
                    Accessible.role: Accessible.MenuItem
                    Accessible.name: modelData[1]
                    Accessible.onPressAction: root.choose(modelData[0])
                    LiveIcon { x: 11; anchors.verticalCenter: parent.verticalCenter; name: row.modelData[2]; size: 17; color: root.pal.brand; lively: list.currentIndex === row.index && menu.opened }
                    Txt { x: 39; anchors.verticalCenter: parent.verticalCenter; text: row.modelData[1]; pal: root.pal; wrapMode: Text.NoWrap }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: list.currentIndex = row.index; onClicked: root.choose(row.modelData[0]) }
                }
            }
            Rectangle { x: 8; y: list.height + 6; width: parent.width - 16; height: 1; color: root.pal.line }
            Txt { id: tells; x: 11; y: list.height + 13; width: parent.width - 22; pal: root.pal; kind: "small"; text: "Opens the feedback page. Your note goes to the maker." }
        }
    }
}
