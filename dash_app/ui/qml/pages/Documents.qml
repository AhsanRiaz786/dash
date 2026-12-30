import QtQuick
import Dash

Scroll {
    id: page
    Column {
        width: parent.width; spacing: 5
        RollText { arrive: true; text: "Documents"; kind: "display"; font.pixelSize: 30 }
        Txt { width: parent.width; text: "Dash looks here first."; color: Theme.c.soft }
    }
    DocumentDrop { width: parent.width }
    FileNotes { width: parent.width }
    Files { width: parent.width }
    AboutYou { width: parent.width }
    Group {
        title: "How Dash uses them"; icon: "sliders-horizontal"
        SettingRow { title: "Use my documents"; Flip { name: "Use my documents"; on: Prefs.v.documents_use; onToggled: v => Prefs.set("documents.use", v) } }
        SettingRow { title: "How much to look up"; note: "More is fuller, and a little slower."; enabled: Prefs.v.documents_use; Slide { name: "Parts of your documents for each answer"; unit: value === 1 && !dragging ? " part" : " parts"; low: 1; high: 10; value: Prefs.v.documents_passages; onMoved: v => Prefs.set("documents.passages", v) } }
        SettingRow { last: true; title: "Read everything again"; Push { small: true; text: "Read again"; icon: "refresh-cw"; enabled: Docs.items.length > 0 && !Docs.busy; busy: Docs.busy === "your documents"; onClicked: Docs.reindex() } }
    }
}
