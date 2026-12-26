import QtQuick
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26
    property bool more: false
    property string open: Prefs.v.provider      // the provider whose tools show
    Connections { target: Prefs; function onChanged() { if (page.first !== Prefs.v.provider) page.open = page.first = Prefs.v.provider } }
    property string first: Prefs.v.provider
    Component.onCompleted: first = Prefs.v.provider
    readonly property var cards: [
        ["groq", "Groq", "Answers in about a second."],
        ["groq_backup", "Second Groq key", "Optional. Used when the first one reaches its limit."],
        ["gemini", "Google Gemini", "Also reads screenshots."],
        ["ollama", "Ollama", "Free and private. Needs the Ollama app and a model downloaded in it."],
        ["other", "Another provider", "OpenAI, OpenRouter, LM Studio and others. You need its address."]]
    Group {
        title: "Who answers"; icon: "zap"
        SettingRow { title: "First choice"; note: ({ groq: "Fastest. Good for live conversation.", gemini: "Strong with pictures and long questions.", ollama: Accounts.local ? "Runs on this computer. Nothing leaves it." : Accounts.private ? "Runs on another computer of yours. No company sees your questions." : Accounts.cloud ? "This model runs on Ollama's servers, so your questions go there." : "Runs on a server somewhere else, and your questions go there.", other: "Your own choice, set up below." })[Prefs.v.provider]; Segments { small: true; name: "First choice"; options: [{ id: "groq", label: "Groq" }, { id: "gemini", label: "Gemini" }, { id: "ollama", label: "Ollama" }, { id: "other", label: "Other" }]; value: Prefs.v.provider; onPicked: id => Prefs.set("provider", id) } }
        SettingRow { last: true; enabled: !Accounts.alone; title: "Try the next one if it fails"; note: enabled ? "Uses any other key you have saved." : Prefs.v.provider === "ollama" ? "Off for Ollama, so nobody else gets your questions." : Accounts.private ? "Off, because your own server keeps questions at home." : "Off for this server, so nobody else gets your questions."; Flip { name: "Try the next one if it fails"; on: Prefs.v.provider_fallback && !Accounts.alone; onToggled: v => Prefs.set("provider.fallback", v) } }
    }
    Frame {
        title: "Keys"; icon: "key-round"; note: "A key is a password that lets Dash use your account."
        foot: "Kept in " + Desk.key_store + ", never in a file. Each one goes only to its own provider."
        Column {
            width: parent.width
            Repeater {
                // The one that answers first comes first.
                model: page.cards.filter(c => c[0].startsWith(Prefs.v.provider)).concat(page.cards.filter(c => !c[0].startsWith(Prefs.v.provider)))
                Item {
                    id: row
                    required property var modelData
                    required property int index
                    visible: modelData[0] !== "groq_backup" || page.more || Accounts.hints.groq_backup
                    width: parent?.width ?? 0; height: visible ? one.height : 0
                    KeyCard { id: one; bare: true; width: parent.width; pad: 16; steps: which === Prefs.v.provider; which: row.modelData[0]; title: row.modelData[1]; note: row.modelData[2]; wide: page.open === which; onTurned: page.open = wide ? "" : which }
                    Rectangle { visible: row.index > 0; x: 16; width: parent.width - 32; height: 1; color: Theme.c.line; opacity: 0.75 }
                }
            }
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
