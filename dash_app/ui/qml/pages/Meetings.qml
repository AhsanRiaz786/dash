import QtQuick
import QtQuick.Dialogs
import Dash

// Every meeting in one list, with the person's own tasks on top. A press opens one as a page of its own.
Item {
    id: page
    property int open: -1
    readonly property bool none: Notes.items.length === 0
    readonly property var here: Notes.items.find(one => one.id === open && one.written) ?? null
    property var shown: ({})             // stays while its page goes away
    onHereChanged: if (here) shown = here
    function look() { const wanted = Window.window?.meeting ?? -1; if (wanted >= 0) { open = wanted; Window.window.meeting = -1 } }
    function erase(id) { Window.window.ask("Delete this meeting?", "Its notes and tasks go for good.", "Delete it", () => Notes.remove(id), "", "Keep it") }
    Component.onCompleted: { Notes.refresh(); Qt.callLater(look) }
    Connections { target: Notes; function onNoted(id) { page.open = id } }
    Connections { target: page.Window.window; function onMeetingChanged() { page.look() } }
    FileDialog {
        id: file
        property int meeting: -1
        fileMode: FileDialog.SaveFile; title: "Save these notes"; nameFilters: ["Text (*.txt)"]; defaultSuffix: "txt"
        onAccepted: { const good = Notes.save(meeting, selectedFile); Window.window.say(good ? "Notes saved" : "Dash could not save there. Choose another folder.", good ? "check" : "triangle-alert") }
    }
    Swap {
        anchors.fill: parent
        across: true
        show: page.here ? { page: single, at: 1 } : { page: every, at: 0 }
    }
    Component {
        id: single
        Meeting { meeting: page.shown; onBack: page.open = -1; onSaving: { file.meeting = meeting.id; file.open() } onErased: page.erase(meeting.id) }
    }
    Component {
        id: every
        Scroll {
            id: view
            spacing: 22
            property bool all: false             // every task, also when there are many
            readonly property var found: { if (!find.text.trim()) return Notes.items; const ids = Notes.matching(find.text); return Notes.items.filter(one => ids.includes(one.id)) }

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
                    Item {
                        width: parent.width; height: 44
                        Row { spacing: 10; Chip { name: "list-checks" } Txt { text: "Yours to do"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } Tag { text: Notes.mine.length; anchors.verticalCenter: parent.verticalCenter } }
                        Push { visible: Notes.mine.length > 4; anchors.right: parent.right; small: true; kind: "ghost"; text: view.all ? "Show fewer" : "Show all"; onClicked: view.all = !view.all }
                    }
                    Repeater {
                        model: view.all ? Notes.mine : Notes.mine.slice(0, 4)
                        NoteLine { required property var modelData; required property int index; task: true; entry: modelData; from: modelData.from; last: index === (view.all ? Notes.mine.length : Math.min(4, Notes.mine.length)) - 1; onTicked: done => Notes.done(modelData.id, modelData.at, done) }
                    }
                }
            }
            Field { id: find; visible: Notes.items.length > 3 || text !== ""; width: parent.width; icon: "search"; placeholder: "Search your meetings"; clearable: true; Keys.onEscapePressed: text = "" }
            Column {
                width: parent.width; spacing: 10
                Repeater {
                    model: view.found
                    Column {
                        id: row
                        required property var modelData
                        required property int index
                        readonly property int own: modelData.tasks.filter(one => one.mine && !one.done).length
                        width: parent.width; spacing: 10
                        Txt { visible: row.index === 0 || view.found[row.index - 1]?.day !== row.modelData.day; topPadding: row.index ? 12 : 0; text: row.modelData.day; kind: "label"; color: Theme.c.faint }
                        Panel {
                            id: card
                            width: parent.width; pad: 0; implicitHeight: 78
                            activeFocusOnTab: row.modelData.written
                            Accessible.role: Accessible.Button
                            Accessible.name: row.modelData.title
                            Accessible.onPressAction: press.go()
                            Keys.onReturnPressed: press.go()
                            Keys.onSpacePressed: press.go()
                            scale: press.pressed ? 0.985 : 1
                            Behavior on scale { enabled: Theme.motion; Spring {} }
                            FocusRing { parent: card; target: card; radius: Theme.radius + 3 }
                            MouseArea { id: press; parent: card; function go() { if (row.modelData.written) page.open = row.modelData.id } anchors.fill: parent; enabled: row.modelData.written; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: go() }
                            Item {
                                width: parent.width; height: 78
                                Chip { id: sign; lively: press.containsMouse; x: 18; anchors.verticalCenter: parent.verticalCenter; name: row.modelData.written ? "users" : "pencil" }
                                Column {
                                    anchors { left: sign.right; leftMargin: 14; right: acts.left; rightMargin: 12; verticalCenter: parent.verticalCenter } spacing: 3
                                    Txt { width: parent.width; text: row.modelData.written ? row.modelData.title : row.modelData.writing ? "Writing the notes" : row.modelData.problem?.title ?? "Notes not written yet"; kind: "strong"; maximumLineCount: 1; elide: Text.ElideRight }
                                    Txt { width: parent.width; text: row.modelData.time + ", " + row.modelData.minutes + " min" + (!row.modelData.written && !row.modelData.writing ? ". What was said is kept until the notes are there." : ""); kind: "small"; maximumLineCount: 2; elide: Text.ElideRight }
                                }
                                Row {
                                    id: acts
                                    anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter } spacing: 8
                                    Tag { visible: row.own > 0; text: row.own + (row.own === 1 ? " task for you" : " tasks for you"); anchors.verticalCenter: parent.verticalCenter }
                                    Puff { visible: row.modelData.writing; size: 34; mode: "thinking" }
                                    Push { visible: !row.modelData.written && !row.modelData.writing; small: true; text: "Write them now"; icon: "pencil"; onClicked: Notes.write(row.modelData.id) }
                                    IconPush { visible: !row.modelData.written; size: 32; iconSize: 15; icon: "trash-2"; hint: "Delete this meeting"; onClicked: page.erase(row.modelData.id) }
                                    LiveIcon { visible: row.modelData.written; name: "chevron-right"; size: 17; color: Theme.c.faint; lively: press.containsMouse; anchors.verticalCenter: parent.verticalCenter }
                                }
                            }
                        }
                    }
                }
                Txt { visible: !page.none && !view.found.length; text: "Nothing matches"; color: Theme.c.soft }
            }
            Item {
                visible: page.none && !Notes.taking
                width: parent.width; height: Math.max(380, view.height - 190)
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
    }
}
