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
    Notice { width: parent.width; problem: Docs.problem; closable: true; onClosed: Docs.dismiss() }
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
                        anchors { left: chip.right; leftMargin: 12; right: bin.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        Txt { width: parent.width; text: row.modelData.name; kind: "strong"; font.weight: Font.Medium; maximumLineCount: 1; elide: Text.ElideMiddle }
                        Txt { text: ({ resume: "Résumé", notes: "Notes", code: "Code" })[row.modelData.kind] + ", " + row.modelData.passages + (row.modelData.passages === 1 ? " passage" : " passages") + ", added " + row.modelData.added; kind: "small" }
                    }
                    IconPush { id: bin; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } icon: "trash-2"; hint: "Remove"; onClicked: { Docs.remove(row.modelData.id); Window.window.say("Removed from Dash. Your own file is untouched.", "check") } }
                }
            }
        }
    }
    AboutYou { width: parent.width }
    Group {
        title: "How Dash uses them"; icon: "sliders-horizontal"
        SettingRow { title: "Use my documents"; note: "Turn this off for answers from the model alone."; Flip { name: "Use my documents"; on: Prefs.v.documents_use; onToggled: v => Prefs.set("documents.use", v) } }
        SettingRow { title: "Passages per answer"; note: "More gives the model more to work with, and is slower."; enabled: Prefs.v.documents_use; Slide { name: "Passages per answer"; low: 1; high: 10; value: Prefs.v.documents_passages; onMoved: v => Prefs.set("documents.passages", v) } }
        SettingRow { last: true; title: "Read everything again"; note: "Useful if an answer misses something you know is in there."; Push { small: true; text: "Read again"; icon: "refresh-cw"; enabled: Docs.items.length > 0 && !Docs.busy; busy: Docs.busy === "your documents"; onClicked: Docs.reindex() } }
    }
}
