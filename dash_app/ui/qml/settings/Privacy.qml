import QtQuick
import Dash

Scroll {
    readonly property bool stays: true
    function arrived() { contentY = 0 }
    id: page
    lead: 16; spacing: 26; side: 20
    readonly property string failed: "Not everything could be deleted. Close other programs and try again."
    HelpCard { visible: Desk.can_report; width: parent.width }
    Group {
        title: "What goes where"; icon: "shield"
        Repeater {
            readonly property string whom: Accounts.local ? "" : Accounts.cloud ? "Ollama's own servers" : Prefs.v.provider === "ollama" ? "the computer your Ollama runs on" : Prefs.v.provider === "other" ? "the provider you added" : Words.makers[Prefs.v.provider] + ", the company you chose"
            readonly property string ears: Accounts.stt_private ? "" : (Words.sttMakers[Prefs.v.stt_provider] ?? "your speech provider")
            model: [["ear", "Sound", ears ? "Sent to " + ears + ", which turns it into text. Dash never saves it." + (Prefs.v.audio_words ? " The words Dash should know go along." : "") : "Stays on this computer. Turned into text here, then thrown away."],
                ["message-circle", "Questions", whom ? "Sent to " + whom + ", with a few earlier answers so follow-ups make sense. Selected text too." + (Accounts.reserves.length ? " If that fails, " + Accounts.reserves.join(" or ") + " gets it. You can switch that off under AI account." : "") : "Stay on this computer. Ollama answers them here."],
                ["messages-square", "Practice", whom ? (ears ? "The sound goes to " + ears + ", and the text to " + whom + " for feedback." : "The text of your answer is sent for feedback. The sound stays here.") : (ears ? "The sound goes to " + ears + ". Feedback stays on this computer." : "Stays on this computer, feedback included.")],
                ["file-text", "Documents", whom ? "The files stay here. Parts that match a question are sent with it." : "The files stay here, and so does what Dash reads in them."],
                ["user-round", "About you", whom ? "Your name and what you wrote go with questions about you, and your name with meeting notes. What you are preparing for goes with every question." : "Stays on this computer."],
                ["list-checks", "Meetings", Prefs.v.notes_on ? (whom ? "The text of the whole meeting is sent to write the notes. When you ask about it, the notes go again, with the transcript if you keep it." : "Stay on this computer, notes included.") + (Prefs.v.notes_text ? " Dash keeps all of it here." : " Afterwards only the notes and the words behind them are kept.") : "Nothing is written down. Notes are off." + (whom ? " When you ask about an earlier meeting, its notes are sent." : "")],
                ["scan", "Screenshots", (whom ? "Sent only when you press the shortcut" : "Stay on this computer. Taken only when you press the shortcut") + (Prefs.v.screen_look ? ", or when a question points at your screen." : ".") + (Prefs.v.audio_context ? " While Dash listens it also looks now and then, to learn the names on it. Only the names are kept, until you stop." : "")],
                ["key-round", "Keys", "Kept by " + (Desk.mac ? "your Keychain" : "Windows Credential Manager") + "."],
                ["download", "New versions", "When Dash opens, and once a day, it reads a small file on its website. It sends nothing about you."],
                ["gauge", "Usage", (Prefs.v.help_reports ? "When something breaks, a crash report goes to the makers of Dash, through Sentry. Never your words, sound, files or keys." : "Dash collects nothing.") + " The feedback page opens in your browser and is told only the version and the screen you came from."]]
            Item {
                id: row
                required property var modelData
                required property int index
                width: parent ? parent.width : 0; height: Math.max(50, tells.implicitHeight + 22)
                Icon { id: sign; name: row.modelData[0]; size: 17; color: Theme.c.brand; anchors.verticalCenter: parent.verticalCenter }
                Txt { x: 32; width: 104; text: row.modelData[1]; kind: "strong"; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                Txt { id: tells; x: 140; width: parent.width - 140; text: row.modelData[2]; font.pixelSize: 13; color: Theme.c.soft; anchors.verticalCenter: parent.verticalCenter }
                Rectangle { visible: row.index < 9; anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
            }
        }
    }
    Group {
        title: "Meeting notes"; icon: "list-checks"
        SettingRow { title: "Take notes"; note: "While Dash listens. Tell the others first."; NotesSwitch {} }
        SettingRow { title: "Hear my side too"; note: "So “I’ll send it” becomes your task."; Flip { name: "Hear my side too"; on: Prefs.v.notes_voice; onToggled: v => Prefs.set("notes.voice", v) } }
        SettingRow { title: "Keep the full transcript"; note: "Off: only the words behind each note."; Flip { name: "Keep the full transcript"; on: Prefs.v.notes_text; onToggled: v => Prefs.set("notes.text", v) } }
        SettingRow { last: true; title: "What the others call you"; note: Prefs.v.notes_name || "So Dash knows which tasks are yours."; Push { small: true; text: Prefs.v.notes_name ? "Change" : "Add"; next: true; onClicked: Window.window.open("profile") } }
    }
    Group {
        title: "Memory"; icon: "history"
        SettingRow { title: "Save history"; note: "On this computer only."; Flip { name: "Save history"; on: Prefs.v.history_save; onToggled: v => Prefs.set("history.save", v) } }
        SettingRow { title: "Learn what I usually do"; note: "Only what and when, for the start page."; Flip { name: "Learn what I usually do"; on: Prefs.v.app_suggest; onToggled: v => Prefs.set("app.suggest", v) } }
        SettingRow { last: true; title: "Carry on after a restart"; Flip { name: "Carry on after a restart"; on: Prefs.v.memory_resume; onToggled: v => Prefs.set("memory.resume", v) } }
    }
    Group {
        title: "Your data"; icon: "hard-drive"
        SettingRow { title: "Open the data folder"; Push { small: true; text: "Open"; icon: "folder"; onClicked: Desk.open("data") } }
        SettingRow { title: "Delete history"; Push { small: true; kind: "bad"; text: "Delete"; icon: "trash-2"; onClicked: Window.window.ask("Delete all history?", "Every saved question and answer goes for good.", "Delete all", () => { if (Past.clear()) Window.window.say("History deleted", "check") }, "", "Keep my history") } }
        SettingRow { title: "Delete meetings"; Push { small: true; kind: "bad"; text: "Delete"; icon: "trash-2"; onClicked: Window.window.ask("Delete all meetings?", "Every note and task goes for good.", "Delete all", () => { if (Notes.clear()) Window.window.say("Meetings deleted", "check"); else Window.window.say(page.failed, "triangle-alert") }, "", "Keep them") } }
        SettingRow { title: "Delete documents"; note: "Only Dash's copies. Your own files stay."; Push { small: true; kind: "bad"; text: "Delete"; icon: "trash-2"; onClicked: Window.window.ask("Delete Dash's copies of your documents?", "Your own files are not touched. You can add them again later.", "Delete copies", () => { if (Docs.clear()) Window.window.say("Documents deleted from Dash", "check"); else Window.window.say(page.failed, "triangle-alert") }, "", "Keep them") } }
        SettingRow { title: "Remove keys"; Push { small: true; kind: "bad"; text: "Remove"; icon: "trash-2"; onClicked: Window.window.ask("Remove all keys?", "Dash cannot answer until you add one again.", "Remove keys", () => { if (Accounts.forget_all()) Window.window.say("Keys removed", "check"); else Window.window.say("Your computer did not let Dash remove every key", "triangle-alert") }, "", "Keep them") } }
        SettingRow { last: true; title: "Delete everything about me"; note: "History, meetings, documents, your profile, your own questions and your keys. Settings stay."; Push { small: true; kind: "bad"; text: "Delete all"; icon: "trash-2"; onClicked: Window.window.ask("Delete everything about you?", "History, meetings, Dash's copies of your documents, your profile, your own practice questions and your keys. This cannot be undone.", "Delete everything", () => { Live.clear(); const all = [Coach.forget(), Prefs.forget(), Past.clear(), Notes.clear(), Docs.clear(), Accounts.forget_all(), Desk.drop_damaged()]; if (all.every(Boolean)) Window.window.say("Everything about you is deleted", "check"); else Window.window.say(page.failed, "triangle-alert") }, "", "Keep everything") } }
    }
}
