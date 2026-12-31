import QtQuick

// An answer: prose, and code in its own box with a copy button.
Column {
    id: root
    property var pieces: []
    property var pal: Theme.c
    property int size: 14
    property bool typing: false
    spacing: 10
    Repeater {
        model: root.pieces?.length ?? 0
        Item {
            id: piece
            required property int index
            readonly property var part: root.pieces[index] ?? ({ code: false, text: "" })
            width: root.width
            height: part.code ? box.height : prose.implicitHeight
            Text {
                id: prose
                visible: !piece.part.code
                Accessible.role: Accessible.StaticText
                Accessible.name: text.replace(/\*\*|__|`|^#+ |\\(?=[^\w\s])/gm, "")
                width: parent.width
                text: piece.part.code ? "" : piece.part.text
                textFormat: Text.MarkdownText
                wrapMode: Text.WordWrap
                color: root.pal.ink
                linkColor: root.pal.brand
                lineHeight: piece.part.dense ? 1 : 1.24
                font { family: Theme.text; pixelSize: root.size; letterSpacing: root.size * 0.02 }
            }
            Rectangle {
                id: box
                visible: piece.part.code
                width: parent.width
                height: code.implicitHeight + 50
                radius: 11
                color: root.pal.dark ? "#0E0B0A" : "#17120F"
                border { width: 1; color: root.pal.dark ? root.pal.line : "#17120F" }
                Txt { x: 14; y: 10; text: piece.part.language || "code"; kind: "mono"; font.pixelSize: 12; color: "#9C9089" }
                CopyPush { anchors { right: parent.right; top: parent.top; margins: 4 } value: piece.part.code ? piece.part.text : ""; pal: Theme.night }
                Flickable {
                    anchors { fill: parent; leftMargin: 14; rightMargin: 14; topMargin: 36; bottomMargin: 12 }
                    clip: true
                    contentWidth: code.implicitWidth
                    boundsBehavior: Flickable.StopAtBounds
                    Text {
                        id: code
                        Accessible.role: Accessible.StaticText
                        Accessible.name: text
                        text: piece.part.code ? piece.part.text : ""
                        textFormat: Text.PlainText
                        color: "#EFE8E3"
                        lineHeight: 1.18
                        font { family: Theme.mono; pixelSize: root.size - 1 }
                    }
                }
            }
        }
    }
}
