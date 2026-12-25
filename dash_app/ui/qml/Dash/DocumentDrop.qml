import QtQuick
import QtQuick.Dialogs

// Drop files here or browse for them. Dash sees by itself what they are.
Item {
    id: root
    implicitHeight: 156
    FileDialog { id: files; title: "Choose files for Dash"; fileMode: FileDialog.OpenFiles; nameFilters: ["Documents (" + Docs.types.map(t => "*" + t).join(" ") + ")", "Everything (*)"]; onAccepted: Docs.add(selectedFiles) }
    DropArea { id: drop; anchors.fill: parent; keys: ["text/uri-list"]; onDropped: event => { Docs.add(event.urls); event.accept() } }
    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: drop.containsDrag ? Theme.c.tint : Theme.c.panel
        border { width: drop.containsDrag ? 2 : 1; color: drop.containsDrag ? Theme.c.brand : Theme.c.line }
        Behavior on color { ColorAnimation { duration: Theme.ms(160) } }
        scale: drop.containsDrag ? 1.01 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(220); easing.type: Easing.OutBack } }
    }
    Row {
        anchors.centerIn: parent
        spacing: 22
        Puff { id: puff; size: 88; anchors.verticalCenter: parent.verticalCenter; mode: Docs.busy ? "thinking" : drop.containsDrag ? "listening" : "idle" }
        Item {
            width: Docs.busy ? Math.min(root.width - puff.width - 82, 340) : ask.width; height: 112
            anchors.verticalCenter: parent.verticalCenter
            Column {
                id: ask
                anchors.verticalCenter: parent.verticalCenter
                spacing: 11
                opacity: Docs.busy ? 0 : 1; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Txt { text: drop.containsDrag ? "Let go to add" : "Drop your résumé or notes here"; kind: "strong"; wrapMode: Text.NoWrap }
                Push { text: "Choose files"; icon: "upload"; onClicked: files.open() }
                Txt { text: "PDF, Word, text and code"; kind: "small"; wrapMode: Text.NoWrap }
            }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width; spacing: 11
                opacity: Docs.busy ? 1 : 0; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Txt { width: parent.width; text: "Reading " + Docs.busy; kind: "strong"; elide: Text.ElideMiddle; maximumLineCount: 1 }
                Progress { width: parent.width; value: Docs.progress; unknown: Docs.progress < 0.03 }
                Item {
                    width: parent.width; height: 32
                    Txt { anchors.verticalCenter: parent.verticalCenter; width: parent.width - halt.width - 10; text: "The file stays on this computer."; kind: "small" }
                    Push { id: halt; anchors.right: parent.right; small: true; text: "Stop"; icon: "square"; onClicked: Docs.cancel() }
                }
            }
        }
    }
}
