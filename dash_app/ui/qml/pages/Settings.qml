import QtQuick
import Dash
import "../settings"

// The sections stand beside what they show, in three groups. A small window has them in one row above it.
Item {
    id: page
    readonly property var groups: [
        { label: "Dash", tabs: [{ id: "general", label: "General", icon: "settings" }, { id: "shortcuts", label: "Shortcuts", icon: "keyboard" }] },
        { label: "Answers", tabs: [{ id: "accounts", label: "AI account", icon: "key-round" }, { id: "answers", label: "Answers", icon: "message-circle" }, { id: "listening", label: "Listening", icon: "headphones" }, { id: "overlay", label: "Answer window", icon: "panel-top" }] },
        { label: "Your data", tabs: [{ id: "privacy", label: "Privacy", icon: "shield" }] }]
    readonly property var tabs: groups.reduce((all, group) => all.concat(group.tabs), [])
    readonly property bool roomy: width >= 800
    readonly property real wide: Math.min(width - 72, width > 1120 ? 920 : 760)
    readonly property real edge: Math.max(36, (width - wide) / 2)
    readonly property bool stays: true
    function arrived() { view.first?.welcome() }
    function parted() { view.first?.farewell() }
    property string section: Window.window?.section ?? "general"
    function pick(id) { page.Window.window.section = id }
    RollText { arrive: true; x: page.edge; y: 30; text: "Settings"; kind: "display"; font.pixelSize: 30 }
    Item {
        id: rail
        // One shape glides to the chosen section, also from group to group.
        visible: page.roomy
        x: page.edge - 12; y: 92; width: 176; height: list.height
        property Item goal: null
        Rectangle {
            // The side it moves to goes first and the other one follows, so it stretches like a drop on its way.
            id: drop
            readonly property real place: rail.goal ? rail.goal.parent.y + rail.goal.y : 0
            property bool down: true
            property real begins: place
            property real ends: place + 34
            visible: rail.goal !== null
            onPlaceChanged: down = place >= begins
            // Never longer than a row and a half, or it would hide the names it passes.
            y: down ? Math.max(begins, ends - 52) : begins
            width: parent.width; height: Math.max(24, Math.min(52, ends - begins)); radius: 10; color: Theme.c.picked
            Behavior on begins { enabled: Theme.motion && page.visible; NumberAnimation { duration: drop.down ? 520 : 330; easing { type: Easing.OutBack; overshoot: drop.down ? 0.9 : 1.4 } } }
            Behavior on ends { enabled: Theme.motion && page.visible; NumberAnimation { duration: drop.down ? 330 : 520; easing { type: Easing.OutBack; overshoot: drop.down ? 1.4 : 0.9 } } }
        }
        Column {
            id: list
            width: parent.width; spacing: 18
            Repeater {
                model: page.groups
                Column {
                    id: group
                    required property var modelData
                    width: list.width; spacing: 2
                    Txt { x: 12; height: 24; text: group.modelData.label; kind: "small" }
                    Repeater {
                        model: group.modelData.tabs
                        Item {
                            id: tab
                            required property var modelData
                            readonly property bool on: modelData.id === page.section
                            onOnChanged: if (on) rail.goal = tab
                            Component.onCompleted: if (on) rail.goal = tab
                            width: group.width; height: 34
                            activeFocusOnTab: true
                            Accessible.role: Accessible.PageTab
                            Accessible.name: modelData.label
                            Accessible.selected: on
                            Accessible.onPressAction: page.pick(modelData.id)
                            Keys.onSpacePressed: page.pick(modelData.id)
                            Keys.onReturnPressed: page.pick(modelData.id)
                            scale: over.pressed ? 0.97 : 1
                            Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
                            FocusRing { target: tab; radius: 14 }
                            Rectangle { anchors.fill: parent; radius: 12; color: Theme.c.ink; opacity: over.containsMouse && !tab.on ? 0.06 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } } }
                            LiveIcon { x: tab.on || over.containsMouse ? 14 : 12; Behavior on x { enabled: Theme.motion; Spring { lively: true; epsilon: 0.02 } } anchors.verticalCenter: parent.verticalCenter; name: tab.modelData.icon; size: 17; fill: tab.on; lively: over.containsMouse; color: tab.on ? Theme.c.pickedMark : Theme.c.soft }
                            Txt { x: 40; anchors.verticalCenter: parent.verticalCenter; text: tab.modelData.label; wrapMode: Text.NoWrap; color: tab.on ? Theme.c.pickedInk : Theme.c.ink; Behavior on color { ColorAnimation { duration: Theme.ms(150) } } }
                            MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.pick(tab.modelData.id) }
                        }
                    }
                }
            }
        }
    }
    Segments {
        id: row
        visible: !page.roomy
        x: page.edge; y: 84
        small: true; name: "Settings"
        options: page.tabs.map(one => ({ id: one.id, label: one.label })); value: page.section
        onPicked: id => page.pick(id)
    }
    Swap {
        id: view
        anchors { left: parent.left; leftMargin: page.roomy ? page.edge + 176 : page.edge - 20; right: parent.right; rightMargin: page.roomy ? Math.max(0, page.edge - 20) : page.edge - 20; top: parent.top; topMargin: page.roomy ? 76 : 134; bottom: parent.bottom }
        across: !page.roomy
        function file(id) { return Qt.resolvedUrl("../settings/" + (id === "accounts" ? "ProviderKeys" : id.replace(/^./, c => c.toUpperCase())) + ".qml") }
        // A section that is not built yet waits for the shape beside it, so that neither of them stops halfway.
        property string shown: "general"
        Component.onCompleted: shown = page.section
        Connections { target: page; function onSectionChanged() { if (view.stock[view.file(page.section)] || !page.visible || !Theme.motion) { late.stop(); view.shown = page.section } else late.restart() } }
        Timer { id: late; interval: 300; onTriggered: view.shown = page.section }
        show: ({ page: file(shown), at: page.tabs.findIndex(tab => tab.id === shown) })
        Timer {
            // The other sections are ready by the time they are pressed.
            property int next: 0
            interval: 350; repeat: true; running: page.visible && next < page.tabs.length
            onTriggered: { view.prepare(view.file(page.tabs[next].id), next); next++ }
        }
    }
}
