import QtQuick
import Dash
import "../settings"

Item {
    id: page
    readonly property var tabs: [
        { id: "general", label: "General" }, { id: "answers", label: "Answers" }, { id: "accounts", label: "Keys" }, { id: "listening", label: "Listening" },
        { id: "overlay", label: "Answer window" }, { id: "shortcuts", label: "Shortcuts" }, { id: "privacy", label: "Privacy" }]
    property string section: Window.window?.section ?? "general"
    Txt { x: tabs_.x; y: 30; text: "Settings"; kind: "display"; font.pixelSize: 30 }
    Segments {
        id: tabs_
        x: Math.max(36, (parent.width - 760) / 2); y: 84
        small: page.width < 720; name: "Settings"
        options: page.tabs; value: page.section
        onPicked: id => { page.Window.window.section = id }
    }
    Loader {
        id: view
        anchors { left: parent.left; right: parent.right; top: tabs_.bottom; bottom: parent.bottom; topMargin: 10 }
        source: "../settings/" + page.section.replace(/^./, c => c.toUpperCase()) + ".qml"
        opacity: 1
        onSourceChanged: if (Theme.motion) enter.restart()
        ParallelAnimation {
            id: enter
            NumberAnimation { target: view; property: "opacity"; from: 0; to: 1; duration: 220; easing.type: Easing.OutCubic }
            NumberAnimation { target: view.anchors; property: "topMargin"; from: 22; to: 10; duration: 320; easing.type: Easing.OutCubic }
        }
    }
}
