import QtQuick
import QtQuick.Templates as T

// Tooltip: waits a moment, then settles below its parent.
T.ToolTip {
    id: root
    property bool shown: false
    property var pal: Theme.c
    // Going from one button to the next, the second label is there at once.
    readonly property bool wanted: shown && text !== ""
    onWantedChanged: { delay = Date.now() - Theme.hinted < 450 ? 0 : 450; visible = wanted }
    onAboutToHide: Theme.hinted = Date.now()
    timeout: 6000
    y: parent.height + 7
    x: Math.round((parent.width - width) / 2)
    margins: 8 + (parent?.Window.window?.edge ?? 0)    // a floating card keeps it inside its own edge
    padding: 6
    leftPadding: 10
    rightPadding: 10
    implicitWidth: contentItem.implicitWidth + 20
    implicitHeight: contentItem.implicitHeight + 12
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(120) }
        NumberAnimation { property: "scale"; from: 0.84; to: 1; duration: Theme.ms(280); easing { type: Easing.OutBack; overshoot: 1.9 } }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) }
        NumberAnimation { property: "scale"; to: 0.92; duration: Theme.ms(120) }
    }
    contentItem: Txt { text: root.text; kind: "label"; color: "#F5F2F0"; wrapMode: Text.NoWrap }
    background: Rectangle { radius: 8; color: root.pal?.dark ? "#3A312C" : "#17120F" }
}
