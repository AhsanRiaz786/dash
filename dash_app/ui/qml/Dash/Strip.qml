import QtQuick

// The bar on top of the small window: what Dash is doing, and the way back to the large one.
Item {
    id: root
    signal grow()
    height: 52
    Mark { x: 12; anchors.verticalCenter: parent.verticalCenter; size: 32 }
    Row {
        x: 54; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        Txt { text: Live.state === "starting" ? "Getting ready" : Live.on ? "Listening" : "Dash"; kind: "strong"; anchors.verticalCenter: parent.verticalCenter }
        Rectangle {
            visible: Live.on; anchors.verticalCenter: parent.verticalCenter; width: 8; height: 8; radius: 4; color: Theme.c.brand
            scale: 1 + Live.level * 1.2
        }
    }
    Row {
        anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
        spacing: 2
        IconPush { size: 36; icon: Live.on ? "square" : "play"; iconSize: 16; hint: Live.on ? "Stop listening" : "Start listening"; visible: Live.on || (Accounts.stt_cloud ? Accounts.stt_ready : Models.ready); onClicked: Live.toggle() }
        IconPush { size: 36; icon: "plus"; hint: "New chat"; visible: Live.count > 0; onClicked: Live.clear() }
        IconPush { size: 36; icon: "window-full"; hint: "Full window  " + (Desk.mac ? "⌘J" : "Ctrl+J"); onClicked: root.grow() }
    }
}
