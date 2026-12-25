import QtQuick
import Dash

// What macOS wants to be asked about first. Windows has no such list, so nothing shows there.
Group {
    id: root
    readonly property var all: [
        ["screen", "Screen and system audio", "To hear this Mac and read a screenshot you ask about. macOS asks you to open Dash again afterwards."],
        ["accessibility", "Accessibility", "For shortcuts and copying the text you select."],
        ["microphone", "Microphone", "Only used when you choose it, and when you practise out loud."]]
    readonly property bool needed: all.some(one => Desk.permissions[one[0]] === false)
    title: "macOS needs your permission"; icon: "lock"
    Repeater {
        model: root.all
        SettingRow {
            required property var modelData
            required property int index
            readonly property bool allowed: Desk.permissions[modelData[0]] ?? true
            title: modelData[1]; note: modelData[2]; last: index === root.all.length - 1
            Push { small: true; text: parent.parent.allowed ? "Allowed" : "Allow"; icon: parent.parent.allowed ? "check" : "external-link"; enabled: !parent.parent.allowed; onClicked: Desk.ask_permission(parent.parent.modelData[0]) }
        }
    }
}
