import QtQuick
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26
    property bool more: false
    readonly property var cards: [
        ["groq", "Groq", "Answers in about a second."],
        ["groq_backup", "Second Groq key", "Optional. Used when the first one reaches its limit."],
        ["gemini", "Google Gemini", "Also reads screenshots."],
        ["ollama", "Ollama", "Free and private. Needs the Ollama app and a model downloaded in it."],
        ["other", "Another provider", "OpenAI, OpenRouter, LM Studio and many others. You need its address. Dash finds a model when you test it."]]
    Group {
        title: "Who answers"; icon: "zap"
        SettingRow { title: "First choice"; note: ({ groq: "Fastest. Good for live conversation.", gemini: "Strong with pictures and long questions.", ollama: Accounts.local ? "Runs on this computer. Nothing leaves it." : "Runs on another computer of yours. No company sees your questions.", other: "Your own choice, set up below." })[Prefs.v.provider]; Segments { small: true; name: "First choice"; options: [{ id: "groq", label: "Groq" }, { id: "gemini", label: "Gemini" }, { id: "ollama", label: "Ollama" }, { id: "other", label: "Other" }]; value: Prefs.v.provider; onPicked: id => Prefs.set("provider", id) } }
        SettingRow { last: true; enabled: !Accounts.private; title: "Try the next one if it fails"; note: enabled ? "Uses any other key you have saved." : Prefs.v.provider === "ollama" ? "Off for Ollama, so no company gets your questions." : "Off, because your own server keeps questions at home."; Flip { name: "Try the next one if it fails"; on: Prefs.v.provider_fallback && !Accounts.private; onToggled: v => Prefs.set("provider.fallback", v) } }
    }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "key-round"; width: 22; height: 22; radius: 7 } Txt { text: "Keys"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Txt { width: parent.width; kind: "small"; text: "Kept in " + Desk.key_store + ", never in a file. A key is a password that lets Dash use your account, and each one goes only to its own provider." }
        Repeater {
            // The one that answers first comes first.
            model: page.cards.filter(c => c[0].startsWith(Prefs.v.provider)).concat(page.cards.filter(c => !c[0].startsWith(Prefs.v.provider)))
            KeyCard { required property var modelData; visible: which !== "groq_backup" || page.more || hint !== ""; width: parent.width; steps: which === Prefs.v.provider; which: modelData[0]; title: modelData[1]; note: modelData[2] }
        }
    }
    Push { small: true; kind: "ghost"; x: -12; text: page.more ? "Hide advanced settings" : "Advanced: second key, models, addresses"; icon: "settings"; onClicked: page.more = !page.more }
    Group {
        visible: page.more
        title: "Models"; icon: "cpu"; note: "Dash comes with good choices. Test a key to pick from everything it can use."
        ModelRow { title: "Groq"; note: "Spoken questions and selected text"; key: "groq.model"; provider: "groq" }
        ModelRow { title: "Groq, pictures"; note: "Screenshots"; key: "groq.vision_model"; provider: "groq" }
        ModelRow { title: "Gemini"; note: "Selected text and screenshots"; key: "gemini.model"; provider: "gemini" }
        ModelRow { title: "Gemini, live"; note: "Spoken questions"; key: "gemini.fast_model"; provider: "gemini" }
        ModelRow { title: "Ollama"; note: "Everything"; key: "ollama.model"; provider: "ollama" }
        ModelRow { last: true; title: "Another provider"; note: "Everything. Pick one that reads pictures if you use screenshots."; key: "other.model"; provider: "other" }
    }
    Group {
        visible: page.more
        title: "Server addresses"; icon: "plug"; note: "Only for people who run their own server. Your key goes to the address you enter."
        ModelRow { title: "Groq"; key: "groq.url"; provider: "" }
        ModelRow { title: "Gemini"; key: "gemini.url"; provider: "" }
        ModelRow { last: true; title: "Ollama"; key: "ollama.url"; provider: "" }
    }
}
