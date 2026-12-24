import QtQuick
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26
    property bool more: false
    Group {
        title: "Who answers"; icon: "zap"
        SettingRow { title: "First choice"; note: ({ groq: "Fastest. Good for live conversation.", gemini: "Strong with pictures and long questions.", ollama: "Runs on this computer. Nothing leaves it." })[Prefs.v.provider]; Segments { small: true; name: "First choice"; options: [{ id: "groq", label: "Groq" }, { id: "gemini", label: "Gemini" }, { id: "ollama", label: "Ollama" }]; value: Prefs.v.provider; onPicked: id => Prefs.set("provider", id) } }
        SettingRow { last: true; title: "Try the next one if it fails"; note: "Uses any other key you have saved."; Flip { name: "Try the next one if it fails"; on: Prefs.v.provider_fallback; onToggled: v => Prefs.set("provider.fallback", v) } }
    }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "key-round"; width: 22; height: 22; radius: 7 } Txt { text: "Keys"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Txt { width: parent.width; kind: "small"; text: "Kept in " + (Desk.mac ? "your Keychain" : "Windows Credential Manager") + ", never in a file. Each key is sent only to its own provider." }
        KeyCard { width: parent.width; which: "groq"; title: "Groq"; note: "Answers in about a second." }
        KeyCard { width: parent.width; which: "groq_backup"; title: "Second Groq key"; note: "Optional. Used when the first one reaches its limit." }
        KeyCard { width: parent.width; which: "gemini"; title: "Google Gemini"; note: "Also reads screenshots." }
        KeyCard { width: parent.width; which: "ollama"; title: "Ollama"; note: "Free and private. Needs the Ollama app on this computer." }
    }
    Group {
        title: "Models"; icon: "cpu"; note: "Test a key to choose from the models it can use."
        ModelRow { title: "Groq"; note: "Spoken questions and selected text"; key: "groq.model"; provider: "groq" }
        ModelRow { title: "Groq, pictures"; note: "Screenshots"; key: "groq.vision_model"; provider: "groq" }
        ModelRow { title: "Gemini"; note: "Selected text and screenshots"; key: "gemini.model"; provider: "gemini" }
        ModelRow { title: "Gemini, live"; note: "Spoken questions"; key: "gemini.fast_model"; provider: "gemini" }
        ModelRow { last: true; title: "Ollama"; note: "Everything"; key: "ollama.model"; provider: "ollama" }
    }
    Push { small: true; kind: "ghost"; text: page.more ? "Hide server addresses" : "Server addresses"; icon: "settings"; onClicked: page.more = !page.more }
    Group {
        visible: page.more
        title: "Server addresses"; icon: "plug"; note: "Only change these for a company gateway or your own server."
        ModelRow { title: "Groq"; key: "groq.url"; provider: "" }
        ModelRow { title: "Gemini"; key: "gemini.url"; provider: "" }
        ModelRow { last: true; title: "Ollama"; key: "ollama.url"; provider: "" }
    }
}
