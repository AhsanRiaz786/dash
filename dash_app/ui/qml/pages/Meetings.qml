import QtQuick
import QtQuick.Dialogs
import Dash

Scroll {
    id: page
    spacing: 22
    property int open: -1
    readonly property bool none: Notes.items.length === 0
    Component.onCompleted: { Notes.refresh(); const first = Notes.items[0]; if (first?.written) open = first.id }
    Connections { target: Notes; function onNoted(id) { page.open = id } }
    FileDialog {
        id: file
        property int meeting: -1
        fileMode: FileDialog.SaveFile; title: "Save these notes"; nameFilters: ["Text (*.txt)"]; defaultSuffix: "txt"
        onAccepted: { const good = Notes.save(meeting, selectedFile); Window.window.say(good ? "Notes saved" : "Dash could not save there. Choose another folder.", good ? "check" : "triangle-alert") }
    }

    Item {
        width: parent.width; height: 44
        RollText { arrive: true; text: "Meetings"; kind: "display"; font.pixelSize: 30; anchors.verticalCenter: parent.verticalCenter }
        Row {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 12
            Txt { visible: Prefs.v.notes_on; text: "Full transcript"; kind: "label"; color: Theme.c.soft; anchors.verticalCenter: parent.verticalCenter }
            Flip { visible: Prefs.v.notes_on; name: "Full transcript"; on: Prefs.v.notes_text; onToggled: v => Prefs.set("notes.text", v); anchors.verticalCenter: parent.verticalCenter }
            Item { visible: Prefs.v.notes_on; width: 6; height: 1 }
            Txt { text: "Take notes"; kind: "label"; color: Theme.c.soft; anchors.verticalCenter: parent.verticalCenter }
            NotesSwitch { anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Rectangle {
        // The meeting that is going on.
        visible: Notes.taking
        width: parent.width; height: 92; radius: Theme.c.plump ? 30 : 18
        color: Theme.c.hero; border { width: 1; color: Theme.c.heroLine } clip: true
        TopLight { light: Theme.deep.topLight; corner: parent.radius }
        Puff { id: puff; x: 24; size: 52; anchors.verticalCenter: parent.verticalCenter; level: Live.level; mode: "listening" }
        Column {
            anchors { left: puff.right; leftMargin: 18; right: stop.left; rightMargin: 16; verticalCenter: parent.verticalCenter } spacing: 2
            Txt { text: "Taking notes, " + Notes.lasted; kind: "heading"; font.features: { "tnum": 1 } color: Theme.c.heroInk }
            Txt { width: parent.width; text: Notes.alone ? "Dash can't hear your microphone, so your own words will be missing." : "They are written when you stop listening."; color: Theme.c.heroSoft; font.pixelSize: 14 }
        }
        Push { id: stop; anchors { right: parent.right; rightMargin: 22; verticalCenter: parent.verticalCenter } pal: Theme.deep; text: "Stop and write"; icon: "square"; onClicked: Live.stop() }
    }
    Panel {
        visible: Notes.mine.length > 0
        width: parent.width; pad: 22
        Column {
            width: parent.width
            Row { spacing: 10; bottomPadding: 8; Chip { name: "list-checks" } Txt { text: "Yours to do"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } Tag { text: Notes.mine.length; anchors.verticalCenter: parent.verticalCenter } }
            Repeater {
                model: Notes.mine
                NoteLine { required property var modelData; required property int index; task: true; entry: modelData; from: modelData.from; last: index === Notes.mine.length - 1; onTicked: done => Notes.done(modelData.id, modelData.at, done) }
            }
        }
    }
    Column {
        width: parent.width; spacing: 10
        Repeater {
            model: Notes.items
            Column {
                id: row
                required property var modelData
                required property int index
                readonly property bool wide: page.open === modelData.id && modelData.written
                readonly property int own: modelData.tasks.filter(one => one.mine).length
                width: parent.width; spacing: 10
                Txt { visible: row.index === 0 || Notes.items[row.index - 1].day !== row.modelData.day; topPadding: row.index ? 12 : 0; text: row.modelData.day; kind: "label"; color: Theme.c.faint }
                Panel {
                    width: parent.width; pad: 0; implicitHeight: head.height + body.implicitHeight; clip: true
                    Item {
                        id: head
                        width: parent.width; height: 72
                        activeFocusOnTab: row.modelData.written
                        Accessible.role: Accessible.Button
                        Accessible.name: row.modelData.title
                        Accessible.onPressAction: press.toggle()
                        Keys.onReturnPressed: press.toggle()
                        Keys.onSpacePressed: press.toggle()
                        FocusRing { target: head; radius: Theme.radius; anchors.margins: 0 }
                        MouseArea { id: press; function toggle() { page.open = row.wide ? -1 : row.modelData.id } anchors.fill: parent; enabled: row.modelData.written; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: toggle() }
                        Chip { id: sign; lively: press.containsMouse; x: 18; anchors.verticalCenter: parent.verticalCenter; name: row.modelData.written ? "users" : "pencil" }
                        Column {
                            anchors { left: sign.right; leftMargin: 14; right: acts.left; rightMargin: 12; verticalCenter: parent.verticalCenter } spacing: 2
                            Txt { width: parent.width; text: row.modelData.written ? row.modelData.title : row.modelData.writing ? "Writing the notes" : row.modelData.problem?.title ?? "Notes not written yet"; kind: "strong"; maximumLineCount: 1; elide: Text.ElideRight }
                            Txt { width: parent.width; text: row.modelData.time + ", " + row.modelData.minutes + " min" + (row.own ? ", " + row.own + (row.own === 1 ? " task for you" : " tasks for you") : "") + (!row.modelData.written && !row.modelData.writing ? ". What was said is kept until the notes are there." : ""); kind: "small"; maximumLineCount: 2; elide: Text.ElideRight }
                        }
                        Row {
                            id: acts
                            anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter } spacing: 6
                            Puff { visible: row.modelData.writing; size: 34; mode: "thinking" }
                            Push { visible: !row.modelData.written && !row.modelData.writing; small: true; text: "Write them now"; icon: "pencil"; onClicked: Notes.write(row.modelData.id) }
                            IconPush { visible: !row.modelData.written; size: 32; iconSize: 15; icon: "trash-2"; hint: "Delete this meeting"; onClicked: row.erase() }
                            Icon { visible: row.modelData.written; name: "chevron-down"; size: 17; color: Theme.c.faint; anchors.verticalCenter: parent.verticalCenter; rotation: row.wide ? 180 : 0; Behavior on rotation { enabled: Theme.motion; Spring {} } }
                        }
                    }
                    Fold {
                        id: body
                        y: head.height; width: parent.width; open: row.wide
                        Column {
                            x: 24; width: parent.width - 48; spacing: 20; bottomPadding: 18
                            Txt { visible: text !== ""; width: parent.width; text: row.modelData.gist; color: Theme.c.soft }
                            Repeater {
                                model: [["For you", row.modelData.tasks.filter(one => one.mine), true], ["For others", row.modelData.tasks.filter(one => !one.mine), true], ["Decided", row.modelData.decisions, false], ["Still open", row.modelData.open, false]].filter(one => one[1].length)
                                Column {
                                    id: part
                                    required property var modelData
                                    width: parent.width
                                    Txt { text: part.modelData[0]; kind: "label"; color: Theme.c.brand }
                                    Repeater { model: part.modelData[1]; NoteLine { required property var modelData; required property int index; task: part.modelData[2]; entry: modelData; last: index === part.modelData[1].length - 1; onTicked: done => Notes.done(row.modelData.id, modelData.at, done) } }
                                }
                            }
                            Column {
                                // Everything that was said, for those who keep it.
                                id: whole
                                property bool shown: false
                                visible: row.modelData.whole.length > 0
                                width: parent.width; spacing: 10
                                Row {
                                    spacing: 4
                                    Push { small: true; icon: "file-text"; text: whole.shown ? "Hide the transcript" : "Full transcript"; onClicked: whole.shown = !whole.shown }
                                    CopyPush { visible: whole.shown; anchors.verticalCenter: parent.verticalCenter; value: whole.shown ? Notes.transcript(row.modelData.id) : "" }
                                }
                                Repeater {
                                    model: whole.shown && row.wide ? row.modelData.whole : []
                                    Item { required property var modelData; width: parent ? parent.width : 0; height: words.implicitHeight; Txt { text: parent.modelData.time; kind: "small"; font.features: { "tnum": 1 } } Txt { id: words; x: 56; width: parent.width - 56; text: (parent.modelData.me ? "You: " : "") + parent.modelData.text; font.pixelSize: 13; color: Theme.c.soft } }
                                }
                            }
                            Txt { visible: !row.modelData.tasks.length && !row.modelData.decisions.length && !row.modelData.open.length; width: parent.width; text: "Dash found no tasks or decisions."; kind: "small" }
                            Txt { visible: row.modelData.alone; width: parent.width; text: "Your microphone was off, so your own words are missing."; kind: "small" }
                            Row { spacing: 4; CopyPush { size: 32; value: row.wide ? Notes.text(row.modelData.id) : "" } IconPush { size: 32; iconSize: 15; icon: "download"; hint: "Save as a file"; onClicked: { file.meeting = row.modelData.id; file.open() } } IconPush { size: 32; iconSize: 15; icon: "trash-2"; hint: "Delete this meeting"; onClicked: row.erase() } }
                        }
                    }
                }
                function erase() { const id = modelData.id; Window.window.ask("Delete this meeting?", "Its notes and tasks go for good.", "Delete it", () => Notes.remove(id), "", "Keep it") }
            }
        }
    }
    Item {
        visible: page.none && !Notes.taking
        width: parent.width; height: Math.max(380, page.height - 190)
        Empty {
            anchors.centerIn: parent; width: parent.width - 40
            mood: "asleep"
            title: Prefs.v.notes_on ? "Ready for your next meeting" : "No meetings yet"
            note: Prefs.v.notes_on ? "Start listening when the call begins. When you stop, your tasks, the decisions and the open questions appear here." : "Dash can write down who does what, and put your own tasks first. Each one shows the words it comes from."
            Push { text: Prefs.v.notes_on ? "Go to Live" : "Take notes"; icon: Prefs.v.notes_on ? "audio-lines" : "list-checks"; onClicked: if (Prefs.v.notes_on) Window.window.open("session"); else quiet.toggled(true) }
        }
        NotesSwitch { id: quiet; visible: false }
    }
}
