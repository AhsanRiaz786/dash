import QtQuick

// After a mock interview: every answer with its feedback.
Column {
    id: root
    readonly property var all: Coach.mock_answers
    readonly property int waiting: all.filter(one => one.status === "reading").length
    readonly property int average: all.length ? Math.round(all.reduce((sum, one) => sum + one.seconds, 0) / all.length) : 0
    spacing: 12
    Rectangle {
        width: parent.width; height: 112; radius: 20
        color: Theme.day.deep; border { width: 1; color: Theme.night.line }
        CoachFace { id: face; anchors { left: parent.left; leftMargin: 26; verticalCenter: parent.verticalCenter } size: 62; mode: root.waiting ? "working" : "pleased" }
        Column {
            anchors { left: face.right; leftMargin: 20; right: parent.right; rightMargin: 24; verticalCenter: parent.verticalCenter }
            spacing: 4
            Txt { text: root.waiting ? "Reading your answers" : "That's the interview done"; kind: "title"; color: "#F5F2F0" }
            Status { pal: Theme.night; busy: root.waiting > 0; color: "#BDB3AC"; text: root.waiting ? root.waiting + " of " + root.all.length + " still to read" : root.all.length + " answers, about " + root.average + " seconds each" }
        }
    }
    Repeater {
        model: root.all.length
        Panel {
            id: one
            required property int index
            readonly property var entry: root.all[index] ?? ({})
            width: root.width
            Column {
                width: parent.width; spacing: 10
                Txt { width: parent.width; text: one.entry.question ?? ""; kind: "heading" }
                Txt { width: parent.width; text: one.entry.answer ?? ""; color: Theme.c.soft; maximumLineCount: 3; elide: Text.ElideRight }
                Row { visible: one.entry.status === "reading"; spacing: 10; Orb { mode: "thinking"; side: 20; ink: Theme.c.brand } Status { busy: true; text: "Reading this answer" } }
                Repeater {
                    model: one.entry.status === "done" ? [["worked", "check", "What worked"], ["improve", "pencil", "What to change"], ["try", "message-circle", "Try saying"]].filter(p => one.entry[p[0]]) : []
                    Row {
                        id: part
                        required property var modelData
                        width: one.width - 40; spacing: 11
                        Icon { y: 2; name: part.modelData[1]; size: 15; color: part.modelData[0] === "improve" ? Theme.c.warmInk : Theme.c.brand }
                        Txt { text: part.modelData[2]; width: 100; kind: "label"; y: 1; color: Theme.c.soft }
                        Txt { width: part.width - 137; text: one.entry[part.modelData[0]]; font.italic: part.modelData[0] === "try" }
                    }
                }
                Notice { width: parent.width; problem: one.entry.status === "failed" ? one.entry.problem : null; action: "Try again"; onActed: Coach.read_again(one.index) }
            }
        }
    }
    Row {
        spacing: 9
        Push { text: "Another round"; kind: "main"; icon: "rotate-ccw"; onClicked: Coach.start_mock(Coach.mock_size) }
        Push { text: "Back to practice"; next: true; onClicked: Coach.leave_mock() }
    }
}
