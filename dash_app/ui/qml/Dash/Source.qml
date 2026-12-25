import QtQuick

// Which of the person's documents Dash looked in for this answer.
Rectangle {
    id: root
    property string file: ""
    property real widest: 400
    property var pal: Theme.c
    property color ink: pal.soft
    width: Math.min(widest, line.implicitWidth); height: 26; radius: 13
    color: Qt.alpha(pal.ink, 0.06)
    Accessible.role: Accessible.StaticText; Accessible.name: words.text
    Row {
        id: line
        leftPadding: 10; rightPadding: 12; spacing: 7
        anchors.verticalCenter: parent.verticalCenter
        Icon { name: "file-text"; size: 13; color: root.ink; anchors.verticalCenter: parent.verticalCenter }
        Txt { id: words; pal: root.pal; kind: "small"; color: root.ink; font.pixelSize: 12; width: Math.min(implicitWidth, root.widest - 42); wrapMode: Text.NoWrap; elide: Text.ElideMiddle; text: "Looked up in " + root.file }
    }
}
