import QtQuick

// A few choices side by side. One shape glides to the chosen one.
Item {
    id: root
    property var options: []          // [{ id, label, icon }]
    property string value: ""
    property string name: ""
    property bool small: false
    signal picked(string id)
    readonly property int at: options.findIndex(o => o.id === value)

    implicitHeight: small ? 34 : 40
    implicitWidth: row.implicitWidth + 8

    Rectangle { anchors.fill: parent; radius: 12; color: Theme.c.sunk; border { width: 1; color: Theme.c.line } }
    Rectangle {
        id: glide
        readonly property Item goal: root.at >= 0 && root.at < tabs.count ? tabs.itemAt(root.at) : null
        visible: goal !== null
        x: goal ? goal.x + 4 : 4; y: 4
        width: goal ? goal.width : 0; height: parent.height - 8
        radius: 9
        color: Theme.c.raised
        border { width: 1; color: Theme.c.line }
        Behavior on x { enabled: Theme.motion; SpringAnimation { spring: 4.6; damping: 0.4; mass: 0.7 } }
        Behavior on width { enabled: Theme.motion; SpringAnimation { spring: 4.6; damping: 0.45; mass: 0.7 } }
        Rectangle { x: 8; y: 1; width: parent.width - 16; height: 1; color: Theme.c.topLight }
    }
    Row {
        id: row
        x: 4; y: 4
        height: parent.height - 8
        Repeater {
            id: tabs
            model: root.options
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
                    LiveIcon {
                        visible: !!tab.modelData.icon; chosen: tab.chosen; lively: press.containsMouse
                        name: tab.modelData.icon ?? ""; size: 15
                        color: tab.chosen ? Theme.c.brand : Theme.c.faint
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Txt {
                        text: tab.modelData.label; kind: "label"; wrapMode: Text.NoWrap
                        color: tab.chosen || press.containsMouse ? Theme.c.ink : Theme.c.soft
                        font.pixelSize: root.small ? 13 : 14
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
                MouseArea { id: press; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.picked(tab.modelData.id) }
            }
        }
    }
}
