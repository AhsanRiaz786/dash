import QtQuick
import Dash

// One meeting: its notes, what was said, what Dash answered meanwhile, and a place to ask about it.
Item {
    id: root
    property var meeting: ({})
    property string tab: "notes"
    property int way: 0                  // the side the next tab comes from
    readonly property var tasks: meeting.tasks ?? []
    readonly property var parts: [["For you", tasks.filter(one => one.mine), true], ["For others", tasks.filter(one => !one.mine), true], ["Decided", meeting.decisions ?? [], false], ["Still open", meeting.open ?? [], false]].filter(one => one[1].length)
    readonly property var helped: { Past.chats; return meeting.id ? Past.during(meeting.began, meeting.lasted) : [] }
    readonly property var whole: { Notes.items; return tab === "transcript" && meeting.id ? Notes.lines(meeting.id) : [] }
    signal back()
    signal saving()
    signal erased()
    function ask(text) { if (text.trim()) { const window = Window.window; Live.ask_meeting(meeting.id, meeting.title, text); window.open("ask") } }
    Keys.onEscapePressed: back()

    Scroll {
        id: view
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: foot.top; bottomMargin: 10 }
        spacing: 18
        Column {
            width: parent.width; spacing: 6
            Push { x: -12; small: true; kind: "ghost"; icon: "chevron-left"; text: "Meetings"; onClicked: root.back() }
            Item {
                width: parent.width; height: Math.max(words.height, acts.height)
                Column {
                    id: words
                    width: parent.width - acts.width - 20; spacing: 4
                    Txt { width: parent.width; text: root.meeting.title ?? ""; kind: "display"; font.pixelSize: 26; maximumLineCount: 3; elide: Text.ElideRight }
                    Txt { width: parent.width; text: [root.meeting.day, root.meeting.time, (root.meeting.minutes ?? 0) + " min"].join(", "); kind: "small" }
                }
                Row {
                    id: acts
                    anchors.right: parent.right; spacing: 4
                    CopyPush { chip: true; value: root.tab === "transcript" ? Notes.transcript(root.meeting.id ?? -1) : Notes.text(root.meeting.id ?? -1) }
                    IconPush { chip: true; icon: "download"; hint: "Save as a file"; onClicked: root.saving() }
                    IconPush { chip: true; icon: "trash-2"; hint: "Delete this meeting"; onClicked: root.erased() }
                }
            }
        }
        Segments {
            name: "Show"; value: root.tab
            options: [{ id: "notes", label: "Notes", icon: "list-checks" }, { id: "transcript", label: "Transcript", icon: "align-left" }].concat(root.helped.length ? [{ id: "answers", label: "Answers", icon: "message-circle" }] : [])
            onPicked: id => { const all = ["notes", "transcript", "answers"]; root.way = Math.sign(all.indexOf(id) - all.indexOf(root.tab)); root.tab = id; view.glideTo(0) }
        }
        Rise {
            visible: root.tab === "notes"; shown: visible; width: parent.width; rise: 46; side: root.way
            Column {
                width: parent.width; spacing: 14
                Txt { visible: text !== ""; width: parent.width; text: root.meeting.gist ?? ""; color: Theme.c.soft; font.pixelSize: 15 }
                Repeater {
                    model: root.parts
                    Panel {
                        id: part
                        required property var modelData
                        width: parent.width; pad: 20
                        Column {
                            width: parent.width
                            Txt { bottomPadding: 4; text: part.modelData[0]; kind: "strong" }
                            Repeater { model: part.modelData[1]; NoteLine { required property var modelData; required property int index; task: part.modelData[2]; entry: modelData; last: index === part.modelData[1].length - 1; onTicked: done => Notes.done(root.meeting.id, modelData.at, done) } }
                        }
                    }
                }
                Txt { visible: !root.parts.length; width: parent.width; text: "Dash found no tasks or decisions."; kind: "small" }
                Txt { visible: !!root.meeting.alone; width: parent.width; text: "Your microphone was off, so your own words are missing."; kind: "small" }
            }
        }
        Rise {
            visible: root.tab === "transcript"; shown: visible; width: parent.width; rise: 46; side: root.way
            Column {
                width: parent.width; spacing: 12
                Repeater {
                    model: root.whole
                    Item {
                        id: said
                        required property var modelData
                        width: parent ? parent.width : 0; height: line.implicitHeight
                        Txt { y: 2; text: said.modelData.time; kind: "small"; font.features: { "tnum": 1 } }
                        Txt { id: line; x: 56; width: parent.width - 56; text: (said.modelData.me ? "You: " : "") + said.modelData.text }
                    }
                }
                Txt { visible: !root.whole.length; width: parent.width; text: Prefs.v.notes_text ? "There is no transcript of this meeting. Dash keeps it from your next one on." : "The transcript of this meeting was not kept."; color: Theme.c.soft }
                Push { visible: !root.whole.length && !Prefs.v.notes_text; icon: "check"; text: "Keep it from now on"; onClicked: Prefs.set("notes.text", true) }
            }
        }
        Rise {
            visible: root.tab === "answers"; shown: visible; width: parent.width; rise: 46; side: root.way
            Column {
                width: parent.width; spacing: 14
                Repeater {
                    model: root.tab === "answers" ? root.helped : []
                    Panel {
                        id: help
                        required property var modelData
                        width: parent.width; pad: 20
                        Column {
                            width: parent.width; spacing: 10
                            Txt { width: parent.width; text: help.modelData.question; kind: "strong" }
                            Answer { width: parent.width; pieces: Live.split(help.modelData.answer) }
                            Row { spacing: 8; Txt { text: help.modelData.time; kind: "small"; anchors.verticalCenter: parent.verticalCenter } CopyPush { value: help.modelData.answer } }
                        }
                    }
                }
            }
        }
    }
    Column {
        id: foot
        x: Math.max(36, (parent.width - width) / 2); width: Math.min(parent.width - 72, parent.width > 1120 ? 920 : 760)
        anchors { bottom: parent.bottom; bottomMargin: 24 }
        spacing: 10
        Flow {
            width: parent.width; spacing: 8
            Repeater { model: ["Write a follow-up mail", "What did I promise?", "Sum it up in three lines"]; Pill { required property string modelData; text: modelData; icon: "chevron-right"; onClicked: root.ask(modelData) } }
        }
        Composer { width: parent.width; placeholder: "Ask about this meeting"; onSent: root.ask(text) }
    }
}
