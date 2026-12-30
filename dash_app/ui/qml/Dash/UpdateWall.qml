import QtQuick

// This version must not be used any more. The only way on is the new one, and it is one press away.
Rectangle {
    id: root
    color: Theme.c.bg
    opacity: 0
    Component.onCompleted: { opacity = 1; now.forceActiveFocus() }
    Behavior on opacity { NumberAnimation { duration: Theme.ms(260) } }
    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons; onWheel: wheel => wheel.accepted = true }
    Column {
        anchors.centerIn: parent
        width: Math.min(460, parent.width - 80); spacing: 12
        Puff { anchors.horizontalCenter: parent.horizontalCenter; size: 150; mode: Updates.state === "failed" ? "worried" : Updates.busy ? "thinking" : "listening" }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; kind: "title"; text: "Update to keep using Dash" }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; color: Theme.c.soft; text: Updates.state === "failed" ? "It did not arrive. Check your connection and try again." : Updates.text || "This version is no longer safe to use. Your notes and settings stay." }
        Item { width: 1; height: 6 }
        Progress { visible: Updates.busy; anchors.horizontalCenter: parent.horizontalCenter; width: 280; value: Updates.part; unknown: Updates.state === "ready" }
        Push { id: now; visible: !Updates.busy; anchors.horizontalCenter: parent.horizontalCenter; kind: "main"; icon: "download"; text: Updates.state === "failed" ? "Try again" : "Update now"; onClicked: Updates.go() }
    }
}
