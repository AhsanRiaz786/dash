import QtQuick
import Dash

Scroll {
    id: page
    Column {
        width: parent.width; spacing: 5
        Txt { text: "Documents"; kind: "display"; font.pixelSize: 30 }
        Txt { width: parent.width; text: "Dash looks here first, so answers use your real experience and your own notes."; color: Theme.c.soft }
    }
    DocumentDrop { width: parent.width }
    FileNotes { width: parent.width }
    Column {
        width: parent.width; spacing: 8
        Repeater {
            model: Docs.items
            Rise {
                id: row
                required property var modelData
                required property int index
                width: parent.width; order: index
                Panel {
                    width: row.width; pad: 0; implicitHeight: 58
                    Chip { id: chip; x: 15; anchors.verticalCenter: parent.verticalCenter; name: ({ resume: "user-round", notes: "file-text", code: "code" })[row.modelData.kind] }
                    Column {
                        anchors { left: chip.right; leftMargin: 12; right: sort.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        Txt { width: parent.width; text: row.modelData.name; kind: "strong"; font.weight: Font.Medium; maximumLineCount: 1; elide: Text.ElideMiddle }
                        Txt { text: "Added " + row.modelData.added; kind: "small" }
                    }
                    Pick { id: sort; anchors { right: bin.left; rightMargin: 6; verticalCenter: parent.verticalCenter } width: 112; height: 34; name: "What this file is"; value: row.modelData.kind; options: [{ id: "resume", label: "Résumé", note: "For questions about you" }, { id: "notes", label: "Notes", note: "Lectures, papers, plans" }, { id: "code", label: "Code", note: "Your own programs" }]; onPicked: id => Docs.sort(row.modelData.id, id) }
                    IconPush { id: bin; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } icon: "trash-2"; hint: "Remove"; onClicked: { const window = Window.window; if (Docs.remove(row.modelData.id)) window.say("Removed from Dash. Your own file is untouched.", "check") } }
                }
            }
        }
    }
    AboutYou { width: parent.width }
    Group {
        title: "How Dash uses them"; icon: "sliders-horizontal"
        SettingRow { title: "Use my documents"; note: "Turn this off for general answers that leave your documents out."; Flip { name: "Use my documents"; on: Prefs.v.documents_use; onToggled: v => Prefs.set("documents.use", v) } }
        SettingRow { title: "How much to look up"; note: "More parts of your documents give fuller answers, a little slower."; enabled: Prefs.v.documents_use; Slide { name: "Parts of your documents for each answer"; unit: value === 1 && !dragging ? " part" : " parts"; low: 1; high: 10; value: Prefs.v.documents_passages; onMoved: v => Prefs.set("documents.passages", v) } }
        SettingRow { last: true; title: "Read everything again"; note: "Useful if an answer misses something you know is in there."; Push { small: true; text: "Read again"; icon: "refresh-cw"; enabled: Docs.items.length > 0 && !Docs.busy; busy: Docs.busy === "your documents"; onClicked: Docs.reindex() } }
    }
}
