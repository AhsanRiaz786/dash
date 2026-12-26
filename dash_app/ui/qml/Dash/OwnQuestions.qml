import QtQuick

// Questions the person brings: written by hand, or made from a job description.
Panel {
    id: root
    signal added()
    property alias input: words.input
    // The questions are written: close this and show the first one.
    property bool wrote: false
    function finish() { if (wrote && !Coach.making) { wrote = false; if (!Coach.problem) root.added() } }
    Connections { target: Coach; function onChanged() { if (Coach.making) root.wrote = true; else if (root.wrote) Qt.callLater(root.finish) } }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "plus"; width: 22; height: 22; radius: 7 } Txt { text: "Your own questions"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Txt { width: parent.width; kind: "small"; text: "Paste a job description and Dash writes questions for it. Or type your own, one on each line." }
        Area { id: words; width: parent.width; enabled: !Coach.making; name: "Job description or questions"; placeholder: "For example: We are looking for a shop manager who can lead a team of six and plan the week."; Component.onCompleted: put(Prefs.v.profile_goal) }
        Row {
            spacing: 9
            Push { text: "Write questions from this"; wait: "Writing questions"; icon: "pencil"; kind: "main"; busy: Coach.making; doing: "composing"; enabled: words.text.trim() !== "" && Accounts.ready; onClicked: Coach.make_own(words.text) }
            Push { text: "Add each line as a question"; icon: "list"; enabled: words.text.trim() !== "" && !Coach.making; onClicked: { const n = Coach.add_own(words.text); Window.window.say(n ? n + (n === 1 ? " question added" : " questions added") : Coach.own.length >= 200 ? "Your list is full. Remove some first." : "Those are already in your list", n ? "check" : "info"); if (n) root.added() } }
        }
        Notice { width: parent.width; problem: Coach.own_busy ? { title: "Your earlier questions are busy", fix: "Another program is using their file. They are safe, and Dash keeps trying.", kind: "wait" } : null }
        Even { visible: Accounts.ready; width: parent.width; kind: "small"; text: "When Dash writes the questions, it also keeps this text in Documents and sends it along with every later question." }
        Txt { visible: !Accounts.ready; width: parent.width; kind: "small"; text: "Dash needs a provider to write questions. Choose one in Settings, AI account. You can add your own lines now." }
        Column {
            visible: Coach.own.length > 0
            width: parent.width; spacing: 0; topPadding: 4
            Repeater {
                model: Coach.own
                Item {
                    id: row
                    required property var modelData
                    required property int index
                    width: parent.width; height: Math.max(40, line.implicitHeight + 16)
                    Rectangle { width: parent.width; height: 1; color: Theme.c.line }
                    Txt { id: line; anchors { left: parent.left; right: bin.left; rightMargin: 10; verticalCenter: parent.verticalCenter } text: row.modelData.text }
                    IconPush { id: bin; anchors { right: parent.right; verticalCenter: parent.verticalCenter } size: 30; iconSize: 14; icon: "x"; hint: "Remove this question"; onClicked: Coach.remove_own(row.index) }
                }
            }
        }
    }
}
