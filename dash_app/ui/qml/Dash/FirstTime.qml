import QtQuick
import Dash

// A short guide for the first real session. Each step ticks when it happens.
Panel {
    id: root
    property int done: 0
    readonly property bool wanted: !Prefs.v.app_guided && (Live.on || done > 0)
    readonly property var steps: [
        ["Play or say a question", "Such as \"Why do we have leap years?\""],
        ["Then pause", "Dash answers when the question ends."],
        ["Read it at the edge of your screen", "It opens there over any app."]]
    function reach(step) { if (wanted) done = Math.max(done, step) }
    function finish() { Prefs.set("app.guided", true) }

    pad: 20
    Connections {
        target: Live
        function onState_changed() { if (Live.state === "hearing") root.reach(1) }
        function onHeard_changed() { if (Live.heard) root.reach(2) }
        function onTurn_changed() { if (Live.turn?.status === "done" && Live.turn.source === "voice") root.reach(3) }
    }
    Timer { interval: 6000; running: root.done === 3; onTriggered: root.finish() }
    Item {
        width: parent.width; height: 96
        Txt { text: root.done === 3 ? "That's all there is to it" : "Your first question"; kind: "heading" }
        IconPush { anchors { right: parent.right; top: parent.top; topMargin: -7; rightMargin: -7 } icon: "x"; hint: "Hide this guide"; size: 30; onClicked: root.finish() }
        Row {
            id: row
            y: 38; width: parent.width; spacing: 16
            Repeater {
                model: root.steps
                Item {
                    id: step
                    required property var modelData
                    required property int index
                    readonly property bool ticked: root.done > index
                    width: (row.width - 32) / 3; height: 60
                    Rectangle { width: parent.width; height: 4; radius: 2; color: Theme.c.line }
                    Rectangle { width: step.ticked ? parent.width : 0; height: 4; radius: 2; color: Theme.c.brand; Behavior on width { enabled: Theme.motion; SpringAnimation { spring: 4.4; damping: 0.5; mass: 0.8; epsilon: 0.2 } } }
                    Txt { id: name; y: 15; width: parent.width; text: step.modelData[0]; kind: "strong"; wrapMode: Text.NoWrap; elide: Text.ElideRight; color: step.index <= root.done ? Theme.c.ink : Theme.c.soft }
                    Txt { y: 37; width: parent.width; text: step.modelData[1]; kind: "small"; wrapMode: Text.NoWrap; elide: Text.ElideRight }
                }
            }
        }
    }
}
