import QtQuick

// Several lines of text that grow until they need to scroll.
Rectangle {
    id: root
    property alias text: input.text
    property alias input: input
    property string placeholder: ""
    property string name: placeholder
    property int most: 220
    property int least: 92
    property bool roomy: false         // larger words and more air, when it is the main thing on a page
    function put(words) { input.text = words; input.cursorPosition = input.length }      // typing goes on after them
    signal edited()
    signal handed()                     // Ctrl and Enter

    implicitHeight: Math.min(most, Math.max(least, input.contentHeight + (root.roomy ? 38 : 28)))
    implicitWidth: 320
    radius: Theme.c.plump ? 20 : 12
    color: Theme.c.raised
    border.width: input.activeFocus ? 2 : 1
    border.color: input.activeFocus ? Theme.c.brand : Theme.rim
    opacity: enabled ? 1 : 0.6
    Behavior on implicitHeight { NumberAnimation { duration: Theme.ms(160); easing.type: Easing.OutCubic } }
    Flickable {
        id: view
        anchors { fill: parent; margins: root.roomy ? 18 : 13 }
        clip: true
        contentHeight: input.contentHeight
        boundsBehavior: Flickable.StopAtBounds
        function follow(r) {
            if (contentY > r.y) contentY = r.y
            else if (contentY + height < r.y + r.height) contentY = r.y + r.height - height
        }
        TextEdit {
            id: input
            width: view.width
            height: Math.max(contentHeight, view.height)
            wrapMode: TextEdit.Wrap
            color: Theme.c.ink
            selectionColor: Theme.c.brand
            selectedTextColor: Theme.c.overBrand
            selectByMouse: true
            activeFocusOnTab: true
            font { family: Theme.text; pixelSize: root.roomy ? 16 : 14; letterSpacing: Theme.air }
            Accessible.name: root.name
            onCursorRectangleChanged: view.follow(cursorRectangle)
            onTextChanged: if (activeFocus) root.edited()
            Keys.onPressed: event => { if (event.modifiers & Qt.ControlModifier && (event.key === Qt.Key_Return || event.key === Qt.Key_Enter)) { event.accepted = true; root.handed() } }
            Keys.onTabPressed: event => { nextItemInFocusChain().forceActiveFocus(); event.accepted = true }
            Txt { visible: !input.text; width: parent.width; lineHeight: 1; font.pixelSize: root.roomy ? 16 : 14; text: root.placeholder; color: Theme.c.faint }
        }
    }
}
