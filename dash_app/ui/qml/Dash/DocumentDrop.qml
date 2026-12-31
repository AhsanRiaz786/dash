import QtQuick
import QtQuick.Dialogs

// Drop files here or browse for them. Dash sees by itself what they are.
Item {
    id: root
    readonly property bool low: Docs.items.length > 0      // with files below it, the place to add more is smaller
    property bool loud: true      // the main thing to press on its page
    property bool face: true      // with Dash itself beside the words
    implicitHeight: low ? 104 : 156
    Behavior on implicitHeight { enabled: Theme.motion; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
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
    Edge { active: !drop.containsDrag }
    Row {
        id: middle
        anchors.verticalCenter: parent.verticalCenter
        x: root.low ? 18 : (root.width - width) / 2
        spacing: root.low ? 14 : 22
        Item {
            id: puff
            visible: root.face
            width: !root.face ? 0 : root.low ? 64 : 88; height: width; anchors.verticalCenter: parent.verticalCenter
            Puff { size: 88; anchors.centerIn: parent; scale: parent.width / 88; mode: Docs.busy ? "thinking" : drop.containsDrag ? "listening" : "idle" }
        }
        Item {
            width: Docs.busy ? root.low ? root.width - puff.width - 54 : Math.min(root.width - puff.width - 82, 340) : ask.width; height: root.low ? 80 : 112
            anchors.verticalCenter: parent.verticalCenter
            Column {
                id: ask
                anchors.verticalCenter: parent.verticalCenter
                spacing: root.low ? 3 : 11
                opacity: Docs.busy ? 0 : 1; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Txt { text: drop.containsDrag ? "Let go to add" : root.low ? "Drop more files here" : "Drop your résumé or notes here"; kind: "strong"; wrapMode: Text.NoWrap }
                Push { visible: !root.low; kind: root.loud ? "main" : "plain"; text: "Choose files"; icon: "upload"; onClicked: files.open() }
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
    Push { visible: root.low && !Docs.busy; anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter } text: "Choose files"; icon: "upload"; onClicked: files.open() }
}
