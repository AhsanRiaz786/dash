import QtQuick
import Dash

Scroll {
    lead: 16; spacing: 26
    Group {
        title: "What goes where"; icon: "shield"
        Repeater {
            model: [["ear", "Sound", "Stays on this computer. Turned into text here, then thrown away."], ["message-circle", "Questions", "Sent to the provider you chose, with a few earlier answers so follow-ups make sense."], ["file-text", "Documents", "The files stay here. Parts that match a question are sent with it."], ["user-round", "About you", "Sent with questions about you. What you are preparing for goes with every question."], ["scan", "Screenshots", "Sent to the provider only when you press the shortcut."], ["key-round", "Keys", "Kept by " + (Desk.mac ? "your Keychain" : "Windows Credential Manager") + "."], ["gauge", "Usage", "Dash collects nothing and has no server of its own."]]
            Item {
                id: row
                required property var modelData
                required property int index
                width: parent ? parent.width : 0; height: Math.max(50, tells.implicitHeight + 22)
                Icon { id: sign; name: row.modelData[0]; size: 17; color: Theme.c.brand; anchors.verticalCenter: parent.verticalCenter }
                Txt { x: 32; width: 104; text: row.modelData[1]; kind: "strong"; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                Txt { id: tells; x: 140; width: parent.width - 140; text: row.modelData[2]; font.pixelSize: 13; color: Theme.c.soft; anchors.verticalCenter: parent.verticalCenter }
                Rectangle { visible: row.index < 6; anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
            }
        }
    }
    Group {
        title: "Memory"; icon: "history"
        SettingRow { title: "Save history"; note: "On this computer only."; Flip { name: "Save history"; on: Prefs.v.history_save; onToggled: v => Prefs.set("history.save", v) } }
        SettingRow { title: "Answers to remember"; note: "So a follow-up such as \"how would you improve it?\" makes sense."; Slide { name: "Answers to remember"; low: 0; high: 20; value: Prefs.v.memory_turns; onMoved: v => Prefs.set("memory.turns", v) } }
        SettingRow { title: "Screenshots to remember"; Slide { name: "Screenshots to remember"; low: 0; high: 6; value: Prefs.v.memory_images; onMoved: v => Prefs.set("memory.images", v) } }
        SettingRow { title: "Carry on after a restart"; note: "Remember the last conversation if it was recent."; Flip { name: "Carry on after a restart"; on: Prefs.v.memory_resume; onToggled: v => Prefs.set("memory.resume", v) } }
        SettingRow { last: true; title: "Recent means"; enabled: Prefs.v.memory_resume; Slide { name: "Recent means"; low: 5; high: 1440; step: 5; unit: " min"; value: Prefs.v.memory_resume_minutes; onMoved: v => Prefs.set("memory.resume_minutes", v) } }
    }
    Group {
        title: "Your data"; icon: "hard-drive"
        SettingRow { title: "Open the data folder"; note: "Settings, history, documents and speech files."; Push { small: true; text: "Open"; icon: "folder"; onClicked: Desk.open("data") } }
        SettingRow { title: "Delete history"; Push { small: true; kind: "bad"; text: "Delete"; icon: "trash-2"; onClicked: Window.window.ask("Delete all history?", "Every saved question and answer goes. This cannot be undone.", "Delete all", () => { Past.clear(); Live.clear(); Window.window.say("History deleted", "check") }) } }
        SettingRow { title: "Delete documents"; note: "Only Dash's copies. Your own files stay."; Push { small: true; kind: "bad"; text: "Delete"; icon: "trash-2"; onClicked: Window.window.ask("Delete Dash's copies of your documents?", "Your own files are not touched. You can add them again later.", "Delete copies", () => { Docs.clear(); Window.window.say("Documents deleted from Dash", "check") }) } }
        SettingRow { last: true; title: "Remove keys"; Push { small: true; kind: "bad"; text: "Remove"; icon: "trash-2"; onClicked: Window.window.ask("Remove all keys?", "Dash cannot answer until you add one again.", "Remove keys", () => { Accounts.forget_all(); Window.window.say("Keys removed", "check") }) } }
    }
}
