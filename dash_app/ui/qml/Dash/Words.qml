pragma Singleton
import QtQuick

// Names that more than one screen uses.
QtObject {
    readonly property string unsaved: "This answer could not be saved to your history. Check that your disk has space."
    readonly property string unread: "Dash could not look into your documents for this answer. Restart Dash, or add them again."
    readonly property string saw: "Dash looked at your screen for this one."
    readonly property string unseen: "Dash could not use a picture of your screen, so it answered from the words alone."
    readonly property string fresh: Prefs.v.history_save ? "New topic. Your earlier answers are in Ask." : "New topic. Ask anything."
    function labels() { return Accounts.companies.reduce((all, one) => { all[one.id] = one.label; return all }, {}) }
    readonly property var makers: Object.assign(labels(), { gemini: "Google", claude: "Anthropic", ollama: "Ollama", other: "the provider you added" })
    // The name on a button or a tab.
    readonly property var brief: Object.assign(labels(), { gemini: "Gemini", opencode: "OpenCode", cohere: "Cohere", ollama: "Ollama", other: "Your server" })
    // What gets a person out of a failed answer: the first way, and a quieter second one.
    function ways(kind) {
        const pick = ["Switch model", "switch"], again = ["Ask again", "again"]
        const first = ({ no_key: ["Add a key", "settings.accounts"], bad_key: ["Check the key", "settings.accounts"], address: ["Check the address", "settings.accounts"],
                         no_model: ["Choose a model", "switch"], model_gone: ["Choose a model", "switch"], quota: pick, daily: pick, region: pick })[kind] ?? again
        const second = ["no_key", "no_model", "model_gone", "daily", "region", "offline", "no_notes", "fault"].includes(kind) ? null : kind === "quota" ? ["Add credit", "money"] : pick
        return [first, second]
    }
    function go(way, who) {
        if (way === "again") Live.again()
        else if (way === "money") Desk.open(who + ".money")
        else Desk.wanted(way)
    }
    readonly property var sttMakers: ({ local: "This computer", groq: "Groq", gemini: "Google", elevenlabs: "ElevenLabs", deepgram: "Deepgram", assemblyai: "AssemblyAI", openai: "OpenAI", mistral: "Mistral", other: "the provider you added" })
    readonly property var shortcuts: [
        ["listen", "Start or stop listening"], ["bar", "Open the bar in any app"], ["dictate", "Speak into any app"], ["text", "Ask about the selected text"], ["region", "Ask about part of the screen"],
        ["screen", "Ask about the whole screen"], ["back", "Earlier answer"], ["forward", "Later answer"], ["pin", "Keep answers open"],
        ["hide", "Show or hide the answer window"], ["clear", "Start a new topic"], ["help", "Show this list"], ["groq", "Use Groq first"], ["gemini", "Use Gemini first"]]
    function shortcut(name) { return (shortcuts.find(one => one[0] === name) ?? ["", ""])[1] }
}
