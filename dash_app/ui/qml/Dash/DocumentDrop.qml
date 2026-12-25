import QtQuick
import QtQuick.Dialogs

// Choose what a file is, then drop it or browse for it.
Item {
    id: root
    property string kind: "resume"
    implicitHeight: 168
    FileDialog { id: files; title: "Choose files for Dash"; fileMode: FileDialog.OpenFiles; nameFilters: ["Documents (" + Docs.types.map(t => "*" + t).join(" ") + ")", "Everything (*)"]; onAccepted: Docs.add(selectedFiles, root.kind) }
    DropArea { id: drop; anchors.fill: parent; keys: ["text/uri-list"]; onDropped: event => { Docs.add(event.urls, root.kind); event.accept() } }
    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: drop.containsDrag ? Theme.c.tint : Theme.c.panel
        border { width: drop.containsDrag ? 2 : 1; color: drop.containsDrag ? Theme.c.brand : Theme.c.line }
        Behavior on color { ColorAnimation { duration: Theme.ms(160) } }
        scale: drop.containsDrag ? 1.01 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(220); easing.type: Easing.OutBack } }
    }
    Column {
        anchors.centerIn: parent
        spacing: 13
        visible: !Docs.busy
        Row {
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 11
            Txt { text: "The next file is"; kind: "small"; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.NoWrap }
            Segments { small: true; name: "The next file is"; options: [{ id: "resume", label: "Résumé", icon: "user-round" }, { id: "notes", label: "Notes", icon: "file-text" }, { id: "code", label: "Code", icon: "code" }]; value: root.kind; onPicked: id => root.kind = id }
        }
        Push { anchors.horizontalCenter: parent.horizontalCenter; text: "Choose files"; icon: "upload"; onClicked: files.open() }
        Txt { anchors.horizontalCenter: parent.horizontalCenter; text: drop.containsDrag ? "Let go to add" : "or drop them here. PDF, Word, text and code."; kind: "small"; wrapMode: Text.NoWrap }
    }
    Column {
        anchors.centerIn: parent
        width: Math.min(parent.width - 60, 340)
        spacing: 12
        visible: Docs.busy !== ""
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: "Reading " + Docs.busy; kind: "strong"; elide: Text.ElideMiddle; maximumLineCount: 1 }
        Progress { width: parent.width; value: Docs.progress; unknown: Docs.progress < 0.03 }
        Item {
            width: parent.width; height: 32
            Txt { anchors.verticalCenter: parent.verticalCenter; width: parent.width - halt.width - 10; text: "The file stays on this computer."; kind: "small" }
            Push { id: halt; anchors.right: parent.right; small: true; text: "Stop"; icon: "square"; onClicked: Docs.cancel() }
        }
    }
}
