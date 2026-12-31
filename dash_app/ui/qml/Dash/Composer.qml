import QtQuick

// Where a question is typed: the words on top, one row of buttons below. It grows with the text.
// Enter asks, Shift and Enter starts a new line.
Pane {
    id: root
    property alias text: input.text
    property alias input: input
    property string placeholder: ""
    property bool working: false
    property bool light: false          // what was sent is being worked on
    property string action: "Ask"
    property alias tools: left.data     // buttons at the start of the row
    property alias aside: right.data    // and in front of the button that sends
    readonly property bool ready: input.text.trim() !== "" && enabled
    property bool bare: false           // it stands on a surface of its own
    property real keep: 0               // room for something beside the words
    property string note: ""            // a few words between the buttons
    signal sent()
    signal queued()                     // Enter while an answer is still being written
    signal stopped()

    function put(words) { input.text = words; input.cursorPosition = input.length }      // typing goes on after them
    function enter() { if (root.ready) { if (root.working) root.queued(); else root.sent() } }
    implicitHeight: Math.min(196, Math.max(104, input.contentHeight + 80))
    color: bare ? "transparent" : Theme.c.raised
    border.width: bare ? 0 : 1
    border.color: input.activeFocus ? Theme.rim : hover.hovered ? Qt.tint(Theme.c.ring, Qt.alpha(Theme.c.ink, 0.06)) : Theme.c.ring
    opacity: enabled ? 1 : 0.55
    Behavior on border.color { ColorAnimation { duration: Theme.ms(140) } }
    Behavior on implicitHeight { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
    HoverHandler { id: hover; cursorShape: Qt.IBeamCursor }
    TapHandler { onTapped: input.forceActiveFocus() }
    FocusRing { target: root; radius: root.radius + 3; shown: input.activeFocus && !root.bare }
    Beam { on: root.light; along: true; surface: Theme.c.raised }

    Flickable {
        id: view
        anchors { left: parent.left; leftMargin: root.bare ? 27 : 16; right: parent.right; rightMargin: 16 + root.keep; top: parent.top; topMargin: 15; bottom: row.top; bottomMargin: 13 }
        clip: true
        contentHeight: input.contentHeight
        boundsBehavior: Flickable.StopAtBounds
        TextEdit {
            id: input
            width: view.width; height: Math.max(contentHeight, view.height)
            wrapMode: TextEdit.Wrap; textFormat: TextEdit.PlainText
            color: Theme.c.ink; selectionColor: Theme.c.brand; selectedTextColor: Theme.c.overBrand
            selectByMouse: true; activeFocusOnTab: true
            font { family: Theme.text; pixelSize: 14; letterSpacing: Theme.air }
            Accessible.name: root.placeholder
            onCursorRectangleChanged: { const r = cursorRectangle; if (view.contentY > r.y) view.contentY = r.y; else if (view.contentY + view.height < r.y + r.height) view.contentY = r.y + r.height - view.height }
            Keys.onTabPressed: event => { nextItemInFocusChain().forceActiveFocus(); event.accepted = true }
            Keys.onReturnPressed: event => { if (event.modifiers & Qt.ShiftModifier) { event.accepted = false; return } root.enter() }
            Keys.onEnterPressed: root.enter()
            Txt { visible: !input.text; width: parent.width; elide: Text.ElideRight; wrapMode: Text.NoWrap; text: root.placeholder; color: Theme.c.faint }
        }
    }
    Item {
        id: row
        anchors { left: parent.left; leftMargin: 13; right: parent.right; rightMargin: 13; bottom: parent.bottom; bottomMargin: 13 }
        height: 36
        Row { id: left; spacing: 12 }
        Txt { anchors { left: left.right; leftMargin: 14; right: right.left; rightMargin: 12; verticalCenter: parent.verticalCenter } text: root.note; kind: "small"; color: Theme.c.warmInk; wrapMode: Text.NoWrap; elide: Text.ElideRight; opacity: root.note ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } } }
        Row { id: right; anchors { right: send.left; rightMargin: 12 } spacing: 12 }
        Item {
            id: send
            // With nothing typed it takes down what is said instead.
            readonly property bool speaks: !root.working && input.text === "" && root.enabled
            readonly property bool hearing: speaks && Dictate.phase === "recording"
            readonly property bool writing: speaks && ["opening", "writing"].includes(Dictate.phase)
            property string text: root.working ? "Stop" : hearing ? "Write it down" : speaks ? "Speak" : root.action
            readonly property bool live: root.working || root.ready || speaks
            anchors.right: parent.right
            width: 36; height: 36
            activeFocusOnTab: live
            Accessible.role: Accessible.Button
            Accessible.name: text
            Accessible.onPressAction: press()
            function press() { if (root.working) root.stopped(); else if (root.ready) root.sent(); else if (speaks) { Window.window.put(input); Dictate.toggle() } }
            Keys.onSpacePressed: press()
            Keys.onReturnPressed: press()
            scale: mouse.pressed && live ? 0.96 : 1
            Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
            FocusRing { target: send; anchors.margins: -4; radius: 22 }
            ChipFace { anchors.fill: parent; lit: mouse.containsMouse && send.live }
            Rectangle { anchors.fill: parent; radius: 18; color: Theme.c.brand; opacity: root.ready && !root.working ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
            Rectangle { anchors.centerIn: parent; width: 36 + 14 * Dictate.level; height: width; radius: width / 2; color: Theme.c.warm; opacity: send.hearing ? 0.3 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
            LiveIcon {
                id: sign
                readonly property string wanted: root.working || send.hearing ? "square" : send.speaks ? "mic" : "chevron-right"
                anchors.centerIn: parent; name: wanted; size: wanted === "square" ? 14 : 18
                color: root.ready && !root.working ? Theme.c.overBrand : send.hearing ? Theme.c.brand : Theme.c.ink
                opacity: send.writing ? 0.4 : 1
                lively: mouse.containsMouse && send.live
                onWantedChanged: if (Theme.motion) turn.restart()
                NumberAnimation { id: turn; target: sign; property: "scale"; from: 0.5; to: 1; duration: 350; easing { type: Easing.BezierSpline; bezierCurve: [0.27, 1.06, 0.18, 1, 1, 1] } }
            }
            MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: send.live ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: send.press() }
            Hint { text: send.text; shown: mouse.containsMouse && !mouse.pressed && send.live }
        }
    }
}
