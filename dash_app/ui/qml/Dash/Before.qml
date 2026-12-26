import QtQuick

// What was answered to this question before. One row for each time, and what the coach said unfolds below it.
Column {
    id: root
    property var entries: []
    property int open: -1
    onEntriesChanged: open = -1
    spacing: 8
    Txt { text: "Your earlier answers to this question"; kind: "label"; color: Theme.c.faint }
    Panel {
        width: parent.width; pad: 0
        Column {
            width: parent.width
            Repeater {
                model: root.entries
                Column {
                    id: one
                    required property var modelData
                    required property int index
                    readonly property bool wide: root.open === index
                    width: parent?.width ?? 0
                    Rectangle { visible: one.index > 0; x: 18; width: parent.width - 36; height: 1; color: Theme.c.line; opacity: 0.75 }
                    Item {
                        id: line
                        width: parent.width; height: 48
                        activeFocusOnTab: true
                        Accessible.role: Accessible.Button
                        Accessible.name: "Your answer, " + one.modelData.when + (one.wide ? ", open" : "")
                        Accessible.onPressAction: press()
                        Keys.onReturnPressed: press()
                        Keys.onSpacePressed: press()
                        function press() { root.open = one.wide ? -1 : one.index }
                        FocusRing { target: line; radius: Theme.radius; anchors.margins: 0 }
                        Txt { id: day; x: 18; width: 108; anchors.verticalCenter: parent.verticalCenter; text: one.modelData.when; kind: "label"; color: Theme.c.soft; wrapMode: Text.NoWrap }
                        Txt { anchors { left: day.right; leftMargin: 8; right: arrow.left; rightMargin: 14; verticalCenter: parent.verticalCenter } text: one.modelData.said; wrapMode: Text.NoWrap; elide: Text.ElideRight; opacity: one.wide ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } } }
                        LiveIcon { id: arrow; anchors { right: parent.right; rightMargin: 18; verticalCenter: parent.verticalCenter } name: "chevron-down"; size: 16; color: Theme.c.faint; rotation: one.wide ? 180 : 0; Behavior on rotation { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } } }
                        MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: line.press(); onContainsMouseChanged: arrow.lively = containsMouse }
                    }
                    Fold {
                        width: parent.width; open: one.wide
                        Column {
                            x: 18; width: one.width - 36; spacing: 12; bottomPadding: 18
                            Repeater {
                                model: [["said", "You said"], ["improve", "What to change"], ["try", "Try saying"]].filter(p => one.modelData[p[0]])
                                Item {
                                    id: bit
                                    required property var modelData
                                    width: one.width - 36; height: words.height
                                    Txt { width: 108; text: bit.modelData[1]; kind: "label"; color: Theme.c.soft; anchors.baseline: words.baseline }
                                    Txt { id: words; x: 116; width: parent.width - 116; text: one.modelData[bit.modelData[0]]; maximumLineCount: 8; elide: Text.ElideRight; font.weight: bit.modelData[0] === "try" ? Font.DemiBold : Font.Normal }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
