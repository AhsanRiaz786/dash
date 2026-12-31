import QtQuick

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

    implicitHeight: 34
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

    FocusRing { target: root; radius: 13; pal: root.pal }
    Rectangle {
        anchors.fill: parent; radius: 11; color: root.pal.fieldInk
        opacity: menu.up ? 0.11 : mouse.containsMouse ? 0.055 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
    }
    Row {
        x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 10
        LiveIcon { name: "megaphone"; size: 19; color: root.pal.fieldSoft; lively: mouse.containsMouse || menu.up; anchors.verticalCenter: parent.verticalCenter }
        Txt { opacity: root.narrow ? 0 : 1; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(root.narrow ? 90 : 220) } } text: "Feedback"; color: root.pal.fieldInk; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menu.opened ? menu.close() : menu.open() }
    Hint { text: root.narrow ? "Feedback" : ""; shown: mouse.containsMouse && !menu.opened; x: root.width + 8; y: 4 }

    Drop {
        id: menu
        pal: root.pal; radius: 16
        y: -height - 8
        width: 246; height: list.height + tells.implicitHeight + 32
        padding: 6
        transformOrigin: Drop.BottomLeft
        onOpened: { list.currentIndex = 0; list.forceActiveFocus() }
        onAboutToShow: byMouse = true
        onClosed: if (root.shown) { if (byMouse) Window.window.lastPress = Date.now(); root.forceActiveFocus() }
        property bool byMouse: true      // then no focus frame is left behind
        contentItem: Item {
            ListView {
                id: list
                width: parent.width; height: root.kinds.length * 36
                model: root.kinds
                interactive: false; keyNavigationWraps: true
                Keys.onPressed: event => { menu.byMouse = false; event.accepted = false }
                highlightFollowsCurrentItem: false; highlight: RowGlow { rests: menu.beat < 60; radius: 10; tone: root.pal.ink }
                Keys.onReturnPressed: root.choose(root.kinds[currentIndex][0])
                Keys.onSpacePressed: root.choose(root.kinds[currentIndex][0])
                delegate: Item {
                    id: row
                    required property var modelData
                    required property int index
                    width: list.width; height: 36
                    opacity: menu.part(index); transform: Translate { y: menu.drift(row.index) }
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
