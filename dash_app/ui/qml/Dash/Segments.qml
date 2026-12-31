import QtQuick

// A few choices side by side. One shape glides to the chosen one.
Item {
    id: root
    property var options: []          // [{ id, label, icon }]
    property string value: ""
    property string name: ""
    property bool small: false
    property bool bare: false         // on a surface of its own
    property bool round: false
    signal picked(string id)
    readonly property int at: options.findIndex(o => o.id === value)

    implicitHeight: small ? 34 : 40
    implicitWidth: row.implicitWidth + 8

    Rectangle { visible: !Theme.c.glass && !root.bare; anchors.fill: parent; radius: 12; color: Theme.c.sunk; border { width: 1; color: Theme.c.line } }
    Glass { visible: active && !root.bare; radius: 14; color: Theme.c.sunk; much: 0.6; lens: 12 }
    Rectangle {
        id: glide
        property int built: 0        // a page that is made in the background gets its buttons one by one
        readonly property Item goal: { built; return root.at >= 0 && root.at < tabs.count ? tabs.itemAt(root.at) : null }
        visible: goal !== null
        // The side it moves to goes first and the other side follows.
        property real begins: goal ? goal.x + 4 : 4
        property real ends: goal ? goal.x + 4 + goal.width : 4
        property bool forth: true
        onGoalChanged: if (goal) forth = goal.x + 4 >= x
        x: begins; y: 4
        width: Math.max(0, ends - begins); height: parent.height - 8
        radius: root.round ? height / 2 : 9
        color: Theme.c.picked
        Behavior on begins { enabled: Theme.motion; NumberAnimation { duration: glide.forth ? 400 : 230; easing.type: Easing.OutCubic } }
        Behavior on ends { enabled: Theme.motion; NumberAnimation { duration: glide.forth ? 230 : 400; easing.type: Easing.OutCubic } }
        Rectangle { x: 8; y: 1; width: parent.width - 16; height: 1; color: "#38FFFFFF" }
    }
    Row {
        id: row
        x: 4; y: 4
        height: parent.height - 8
        Repeater {
            id: tabs
            model: root.options
            onItemAdded: glide.built++
            Item {
                id: tab
                required property var modelData
                required property int index
                readonly property bool chosen: index === root.at
                width: inside.implicitWidth + (root.small ? 22 : 28); height: row.height
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: (root.name ? root.name + ": " : "") + modelData.label
                Accessible.checked: chosen
                Accessible.onPressAction: root.picked(modelData.id)
                Keys.onSpacePressed: root.picked(modelData.id)
                Keys.onReturnPressed: root.picked(modelData.id)
                Keys.onRightPressed: { const next = tabs.itemAt(index + 1); if (next) next.forceActiveFocus() }
                Keys.onLeftPressed: { const back = tabs.itemAt(index - 1); if (back) back.forceActiveFocus() }
                FocusRing { target: tab; anchors.margins: -1; radius: 10 }
                Row {
                    id: inside
                    anchors.centerIn: parent
                    spacing: 7
                    scale: press.pressed ? 0.95 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.ms(140) } }
                    Image { visible: !!tab.modelData.maker; width: 15; height: 15; sourceSize: Qt.size(30, 30); source: visible ? "makers/" + tab.modelData.maker + ".svg" : ""; anchors.verticalCenter: parent.verticalCenter; Rectangle { z: -1; anchors { fill: parent; margins: -2 } radius: 6; color: "#FFFFFF" } }
                    LiveIcon {
                        visible: !!tab.modelData.icon; lively: press.containsMouse
                        name: tab.modelData.icon ?? ""; size: 15
                        color: tab.chosen ? Theme.c.pickedMark : press.containsMouse ? Theme.c.ink : Theme.c.faint
                        Behavior on color { ColorAnimation { duration: Theme.ms(150) } }
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Txt {
                        text: tab.modelData.label; kind: "label"; wrapMode: Text.NoWrap
                        color: tab.chosen ? Theme.c.pickedInk : press.containsMouse ? Theme.c.ink : Theme.c.soft
                        Behavior on color { ColorAnimation { duration: Theme.ms(150) } }
                        font.pixelSize: root.small ? 13 : 14
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
                MouseArea { id: press; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.picked(tab.modelData.id) }
            }
        }
    }
}
