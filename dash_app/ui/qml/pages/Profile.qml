import QtQuick
import QtQuick.Dialogs
import Dash

// Everything Dash knows about the person, in one place.
Scroll {
    id: page
    readonly property var resumes: Docs.items.filter(file => file.kind === "resume")
    readonly property bool filled: Prefs.v.notes_name + Prefs.v.profile_about + Prefs.v.profile_goal + Prefs.v.audio_words !== ""
    readonly property int count: Prefs.v.audio_words.split(/[,;\n]/).filter(word => word.trim()).length
    // Another page sent the person here for one of the fields.
    function seek() {
        const what = Window.window?.seek
        if (!what) return
        Window.window.seek = ""
        if (what === "words") Qt.callLater(() => { page.reveal(names); page.Window.window?.put(words.input) })
    }
    readonly property bool stays: true
    function arrived() { contentY = 0; seek() }
    Connections { target: page.Window.window; function onSeekChanged() { if (page.visible) page.seek() } }
    FileDialog { id: files; title: "Choose your résumé"; nameFilters: ["Documents (" + Docs.types.map(t => "*" + t).join(" ") + ")", "Everything (*)"]; onAccepted: Docs.add_as([selectedFile], "resume") }
    Column {
        width: parent.width; spacing: 5
        RollText { arrive: true; text: "Profile"; kind: "display"; font.pixelSize: 30 }
        Txt { width: parent.width; text: "What Dash knows about you."; color: Theme.c.soft }
    }
    AboutYou { width: parent.width }
    Group {
        title: "Your résumé"; icon: "briefcase"
        SettingRow {
            last: true
            title: page.resumes.length ? page.resumes.map(file => file.name).join(", ") : Docs.busy ? "Reading " + Docs.busy : "None yet"
            note: !page.resumes.length ? "Answers about you then use your own experience." : Prefs.v.documents_use ? "Used for questions about you." : "Not used now. Documents are switched off."
            Row {
                spacing: 8; add: PopIn {}
                move: MakeRoom {}
                Push { visible: page.resumes.length > 0 && !Prefs.v.documents_use; small: true; text: "Switch on"; icon: "check"; onClicked: Prefs.set("documents.use", true) }
                Push { visible: page.resumes.length > 0; small: true; text: "Documents"; next: true; onClicked: Window.window.open("documents") }
                Push { visible: !page.resumes.length; small: true; text: "Add it"; icon: "upload"; busy: Docs.busy !== ""; onClicked: files.open() }
            }
        }
    }
    FileNotes { width: parent.width }
    Frame {
        id: names
        width: parent.width; title: "Names and words"; icon: "type"; pad: 16
        Kept { id: words; key: "audio.words"; least: 72; title: "Words Dash should know"; note: "Names and terms, with a comma between them."; example: "For example: Okonkwo, Nordhavn, apixaban, Q4 forecast"; over: page.count > Prefs.room.words ? "Dash uses the first " + Prefs.room.words + "." : "" }
    }
    Row {
        spacing: 6; add: PopIn {}
        move: MakeRoom {}
        Push { small: true; kind: "ghost"; text: "What goes where"; icon: "shield"; onClicked: Window.window.open("settings.privacy") }
        Push { visible: page.filled; small: true; kind: "ghost"; text: "Clear profile"; icon: "trash-2"; onClicked: Window.window.ask("Clear your profile?", "Your name, what you wrote about yourself, what you are preparing for and your words. Documents stay.", "Clear", () => { if (Prefs.forget()) Window.window.say("Profile cleared", "check"); else Window.window.say("It could not be saved. Close other programs and try again.", "triangle-alert") }, "", "Keep it") }
    }
}
