import QtQuick
import Dash
import "../settings"

Item {
    id: page
    readonly property var tabs: [
        { id: "general", label: "General" }, { id: "answers", label: "Answers" }, { id: "accounts", label: "AI account" }, { id: "listening", label: "Listening" },
        { id: "overlay", label: "Answer window" }, { id: "shortcuts", label: "Shortcuts" }, { id: "privacy", label: "Privacy" }]
    readonly property bool stays: true
    function arrived() { view.first?.welcome() }
    function parted() { view.first?.farewell() }
    property string section: Window.window?.section ?? "general"
    RollText { arrive: true; x: tabs_.x; y: 30; text: "Settings"; kind: "display"; font.pixelSize: 30 }
    Segments {
        id: tabs_
        x: Math.max(36, (parent.width - (parent.width > 1120 ? 920 : 760)) / 2); y: 84
        small: page.width < 720; name: "Settings"
        options: page.tabs; value: page.section
        onPicked: id => { page.Window.window.section = id }
    }
    Swap {
        id: view
        anchors { left: parent.left; right: parent.right; top: tabs_.bottom; bottom: parent.bottom; topMargin: 10 }
        across: true
        function file(id) { return Qt.resolvedUrl("../settings/" + (id === "accounts" ? "ProviderKeys" : id.replace(/^./, c => c.toUpperCase())) + ".qml") }
        show: ({ page: file(page.section), at: page.tabs.findIndex(tab => tab.id === page.section) })
        Timer {
            // The other sections are ready by the time they are pressed.
            property int next: 0
            interval: 350; repeat: true; running: page.visible && next < page.tabs.length
            onTriggered: { view.prepare(view.file(page.tabs[next].id), next); next++ }
        }
    }
}
