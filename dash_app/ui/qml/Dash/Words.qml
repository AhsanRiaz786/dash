pragma Singleton
import QtQuick

// Names that more than one screen uses.
QtObject {
    readonly property string unsaved: "This answer could not be saved to your history. Check that your disk has space."
    readonly property string unread: "Dash could not look into your documents for this answer. Restart Dash, or add them again."
    readonly property string saw: "Dash looked at your screen for this one."
    readonly property string unseen: "Dash could not use a picture of your screen, so it answered from the words alone."
    readonly property string fresh: Prefs.v.history_save ? "New topic. Your earlier answers are in History." : "New topic. Ask anything."
    readonly property var makers: ({ groq: "Groq", gemini: "Google", ollama: "Ollama", other: "the provider you added" })
    readonly property var sttMakers: ({ local: "This computer", groq: "Groq", gemini: "Google", elevenlabs: "ElevenLabs", deepgram: "Deepgram", assemblyai: "AssemblyAI", openai: "OpenAI", mistral: "Mistral", other: "the provider you added" })
    readonly property var shortcuts: [
        ["listen", "Start or stop listening"], ["dictate", "Speak into any app"], ["text", "Ask about the selected text"], ["region", "Ask about part of the screen"],
        ["screen", "Ask about the whole screen"], ["back", "Earlier answer"], ["forward", "Later answer"], ["pin", "Keep answers open"],
        ["hide", "Show or hide the answer window"], ["clear", "Start a new topic"], ["help", "Show this list"], ["groq", "Use Groq first"], ["gemini", "Use Gemini first"]]
    function shortcut(name) { return (shortcuts.find(one => one[0] === name) ?? ["", ""])[1] }
}
