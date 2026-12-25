import QtQuick

// Where a question is typed. It grows with the text. Enter asks, Shift and Enter starts a new line.
Rectangle {
    id: root
    property alias text: input.text
    property alias input: input
    property string placeholder: ""
    property bool working: false
    property string icon: "corner-down-left"
    property string action: "Ask"
    readonly property bool ready: input.text.trim() !== "" && enabled
    signal sent()
    signal stopped()

    implicitHeight: Math.min(150, Math.max(52, input.contentHeight + 31))
    radius: 18
    color: Theme.c.raised
    border.width: input.activeFocus ? 2 : 1
    border.color: input.activeFocus ? Theme.c.brand : hover.hovered ? Theme.c.faint : Theme.c.line
    opacity: enabled ? 1 : 0.55
    Behavior on border.color { ColorAnimation { duration: Theme.ms(140) } }
    Behavior on implicitHeight { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
    HoverHandler { id: hover; cursorShape: Qt.IBeamCursor }
    TapHandler { onTapped: input.forceActiveFocus() }

    Flickable {
        id: view
        anchors { left: parent.left; leftMargin: 19; right: send.left; rightMargin: 10; top: parent.top; topMargin: 15; bottom: parent.bottom; bottomMargin: 13 }
        clip: true
        contentHeight: input.contentHeight
        boundsBehavior: Flickable.StopAtBounds
        TextEdit {
            id: input
            width: view.width; height: Math.max(contentHeight, view.height)
            wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText
            color: Theme.c.ink; selectionColor: Theme.c.brand; selectedTextColor: Theme.c.overBrand
            selectByMouse: true; activeFocusOnTab: true
            font { family: Theme.text; pixelSize: 15 }
            Accessible.name: root.placeholder
            onCursorRectangleChanged: { const r = cursorRectangle; if (view.contentY > r.y) view.contentY = r.y; else if (view.contentY + view.height < r.y + r.height) view.contentY = r.y + r.height - view.height }
            Keys.onTabPressed: event => { nextItemInFocusChain().forceActiveFocus(); event.accepted = true }
            Keys.onReturnPressed: event => { if (event.modifiers & Qt.ShiftModifier) { event.accepted = false; return } if (root.ready && !root.working) root.sent() }
            Keys.onEnterPressed: if (root.ready && !root.working) root.sent()
            Txt { visible: !input.text; width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; text: root.placeholder; color: Theme.c.faint; font.pixelSize: 15 }
        }
    }
    Item {
        id: send
        property string text: root.working ? "Stop" : root.action
        readonly property bool live: root.working || root.ready
        anchors { right: parent.right; rightMargin: 8; bottom: parent.bottom; bottomMargin: 8 }
        width: 36; height: 36
        activeFocusOnTab: live
        Accessible.role: Accessible.Button
        Accessible.name: text
        Accessible.onPressAction: press()
        function press() { if (root.working) root.stopped(); else if (root.ready) root.sent() }
        Keys.onSpacePressed: press()
        Keys.onReturnPressed: press()
        scale: mouse.pressed && live ? 0.88 : 1
        Behavior on scale { enabled: Theme.motion; NumberAnimation { duration: mouse.pressed ? 80 : 320; easing.type: Easing.OutBack } }
        FocusRing { target: send; radius: 14 }
        Rectangle { anchors.fill: parent; radius: 12; color: send.live ? Theme.c.brand : Theme.c.sunk; Behavior on color { ColorAnimation { duration: Theme.ms(180) } } }
        Icon { anchors.centerIn: parent; name: root.working ? "square" : root.icon; size: root.working ? 14 : 17; color: send.live ? Theme.c.overBrand : Theme.c.faint; scale: mouse.containsMouse && send.live ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } } }
        MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: send.live ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: send.press() }
        Hint { text: send.text; shown: mouse.containsMouse && !mouse.pressed && send.live }
    }
}
