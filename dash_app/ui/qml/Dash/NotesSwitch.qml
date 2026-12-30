import QtQuick
import QtQuick.Window

// Notes on or off. The first time, it says what that means for the others in the call.
Flip {
    id: root
    name: "Take notes"
    on: Prefs.v.notes_on
    readonly property string whom: Accounts.local ? "" : ({ groq: "Groq", gemini: "Google", ollama: "Ollama" })[Prefs.v.provider] ?? "the provider you added"
    onToggled: wanted => {
        if (!wanted || Prefs.v.notes_told) { Prefs.set("notes.on", wanted); return }
        Window.window.ask("Tell the others first", "While Dash listens, it writes down what is said. " + (whom ? "At the end the text goes to " + whom + ", which writes the notes." : "The notes are written on this computer.") + " The sound is never saved. In many places everybody has to agree to this.", "Take notes", () => { Prefs.set("notes.told", true); Prefs.set("notes.on", true) }, "list-checks", "Not now", true)
    }
}
