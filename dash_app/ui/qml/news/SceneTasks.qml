import QtQuick
import Dash

// Before the next meeting begins, what is still open slides in. One is ticked off, then it starts.
Story {
    id: s
    one: "#3A1A10"; two: "#C8511F"; three: "#FFC9A3"
    path: [[0.05, 470, 292], [0.34, 420, 280], [0.46, 110, 113], [0.56, 110, 113], [0.70, 260, 262], [0.80, 260, 262], [0.92, 470, 292]]
    presses: [[0.49, 0.53], [0.73, 0.78]]
    lines: [[0, "Before your next meeting"], [0.16, "See what is still open"], [0.54, "Tick it off"], [0.76, "And start"]]
    heat: 0.8 * ease(0.72, 0.8) * (1 - ease(0.86, 0.95))
    readonly property bool ticked: t > 0.51
    Repeater {
        model: [{ text: "Call the printer", from: "Monday", at: 0.14 }, { text: "Send Omar the plan", from: "Tuesday", at: 0.21 }]
        Story.Slab {
            id: task
            required property var modelData
            required property int index
            property bool ticked: false
            Binding { target: task; property: "ticked"; value: s.ticked && task.index === 0 }
            readonly property real there: s.t > modelData.at ? s.pop(modelData.at) : 0
            x: 78; y: 82 + index * 70 + 26 * (1 - there); width: 364; height: 60; radius: 20
            opacity: Math.min(1, there * 1.4); visible: opacity > 0
            Rectangle {
                x: 21; y: 19; width: 22; height: 22; radius: 8
                color: task.ticked ? s.kit.brand : "transparent"; border { width: task.ticked ? 0 : 2; color: s.kit.brand }
                Icon { anchors.centerIn: parent; name: "check"; size: 15; color: s.kit.overBrand; visible: task.ticked; scale: s.pop(0.51) }
            }
            Txt { x: 58; anchors.verticalCenter: parent.verticalCenter; text: task.modelData.text; kind: "strong"; font.pixelSize: 17; font.strikeout: task.ticked; color: "#1A1613"; opacity: task.ticked ? 0.5 : 1; wrapMode: Text.NoWrap }
            Txt { anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter } text: task.modelData.from; font.pixelSize: 14; color: "#6B605A"; wrapMode: Text.NoWrap }
        }
    }
    Rectangle {
        readonly property bool on: s.t > 0.75
        x: 260 - width / 2; y: 238; width: on ? 132 : 190; height: 50; radius: 25
        color: s.kit.warm; scale: s.held && s.t > 0.6 ? 0.94 : 1 + 0.05 * s.swing(0.78)
        Behavior on width { enabled: Theme.motion; Spring {} }
        Behavior on scale { NumberAnimation { duration: 110 } }
        Row {
            anchors.centerIn: parent; spacing: 9; visible: !parent.on
            Icon { name: "play"; size: 19; color: "#2B1204"; anchors.verticalCenter: parent.verticalCenter }
            Txt { text: "Start listening"; kind: "strong"; font.pixelSize: 16; color: "#2B1204"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
        }
        Row {
            anchors.centerIn: parent; spacing: 5; visible: parent.on
            Repeater { model: 9; Rectangle { required property int index; anchors.verticalCenter: parent.verticalCenter; width: 5; radius: 2.5; color: "#2B1204"; height: 5 + 22 * (1 - Math.abs(index - 4) / 6) * (0.5 + 0.5 * Math.sin(s.t * 60 + index * 1.8)) } }
        }
    }
}
