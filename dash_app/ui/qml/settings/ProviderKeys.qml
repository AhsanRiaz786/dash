import QtQuick
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26; side: 20
    property bool more: false
    property string open: Prefs.v.provider      // the provider whose tools show
    Connections { target: Prefs; function onChanged() { if (page.first !== Prefs.v.provider) page.open = page.first = Prefs.v.provider } }
    property string first: Prefs.v.provider
    readonly property bool stays: true
    function arrived() { contentY = 0; if (first !== Prefs.v.provider) open = first = Prefs.v.provider }
    // Everybody Dash can ask. The ones that are set up, or being set up, have a card. The rest wait below as tiles.
    readonly property var everybody: Accounts.companies.concat([
        { id: "ollama", label: "Ollama", note: "Free and private. Needs the Ollama app and a model downloaded in it.", free: true },
        { id: "other", label: "Another server", note: "LM Studio, a server at work and others. You need its address.", free: false }])
    property var begun: []                      // opened from its tile
    readonly property var set_up: everybody.filter(one => one.id === Prefs.v.provider || Accounts.able.includes(one.id) || begun.includes(one.id) || Accounts.hints[one.id])
    readonly property var cards: {
        const found = [...set_up].sort((a, b) => (b.id === Prefs.v.provider) - (a.id === Prefs.v.provider))
        const groq = found.findIndex(one => one.id === "groq")
        if (groq >= 0) found.splice(groq + 1, 0, { id: "groq_backup", label: "Second Groq key", note: "Optional. Used when the first one reaches its limit." })
        return found
    }
    function begin(id) { begun = begun.concat([id]); open = id; Qt.callLater(() => page.contentY = 0) }
    Group {
        visible: Accounts.able.length > 1 || !Accounts.alone
        title: "Who answers"; icon: "zap"
        SettingRow {
            title: "First choice"
            note: ({ ollama: Accounts.local ? "Runs on this computer. Nothing leaves it." : Accounts.private ? "Runs on another computer of yours. No company sees your questions." : Accounts.cloud ? "This model runs on Ollama's servers, so your questions go there." : "Runs on a server somewhere else, and your questions go there.", other: "Your own choice, set up below." })[Prefs.v.provider] ?? page.everybody.find(one => one.id === Prefs.v.provider).note
            Pick { name: "First choice"; width: 200; value: Prefs.v.provider; options: page.everybody.filter(one => one.id === Prefs.v.provider || Accounts.able.includes(one.id)).map(one => ({ id: one.id, label: one.label })); onPicked: id => Accounts.use(id, "") }
        }
        SettingRow { last: true; enabled: !Accounts.alone; title: "Try the next one if it fails"; note: enabled ? "" : Prefs.v.provider === "ollama" ? "Off for Ollama, so nobody else gets your questions." : Accounts.private ? "Off, because your own server keeps questions at home." : "Off for this server, so nobody else gets your questions."; Flip { name: "Try the next one if it fails"; on: Prefs.v.provider_fallback && !Accounts.alone; onToggled: v => Prefs.set("provider.fallback", v) } }
    }
    Frame {
        title: "Your accounts"; icon: "key-round"
        foot: "Kept in " + Desk.key_store + ", never in a file. Each key goes only to its own company."
        Column {
            width: parent.width
            Repeater {
                model: page.cards
                Item {
                    id: row
                    required property var modelData
                    required property int index
                    visible: modelData.id !== "groq_backup" || page.more || !!Accounts.hints.groq_backup
                    width: parent?.width ?? 0; height: visible ? one.height : 0
                    KeyCard { id: one; bare: true; width: parent.width; pad: 16; steps: which !== "groq_backup"; which: row.modelData.id; title: row.modelData.label; note: row.modelData.note; wide: page.open === which; onTurned: page.open = wide ? "" : which }
                    Rectangle { visible: row.index > 0; x: 16; width: parent.width - 32; height: 1; color: Theme.c.line; opacity: 0.75 }
                }
            }
        }
    }
    Column {
        visible: rest.count > 0
        width: parent.width; spacing: 12
        Txt { text: "Add another"; kind: "strong" }
        Cards {
            id: tiles
            width: parent.width; columns: width > 700 ? 4 : width > 480 ? 3 : 2
            Repeater {
                id: rest
                model: page.everybody.filter(one => !page.set_up.some(there => there.id === one.id))
                AddTile { required property var modelData; width: tiles.share; maker: modelData.id === "other" ? "" : modelData.id; title: modelData.label; note: modelData.free ? "Free" : ""; hint: modelData.note; onPicked: page.begin(modelData.id) }
            }
        }
    }
    Push { small: true; kind: "ghost"; x: -12; text: page.more ? "Hide advanced settings" : "Advanced: second key, models, addresses"; icon: "settings"; onClicked: page.more = !page.more }
    Group {
        visible: page.more
        title: "Models"; icon: "cpu"
        ModelRow { title: "Groq"; note: "Spoken questions and selected text"; key: "groq.model"; provider: "groq" }
        ModelRow { title: "Groq, pictures"; note: "Screenshots"; key: "groq.vision_model"; provider: "groq" }
        ModelRow { title: "Gemini"; note: "Selected text and screenshots"; key: "gemini.model"; provider: "gemini" }
        ModelRow { title: "Gemini, live"; note: "Spoken questions"; key: "gemini.fast_model"; provider: "gemini" }
        ModelRow { title: "Ollama"; note: "Everything"; key: "ollama.model"; provider: "ollama" }
        Repeater {
            model: Accounts.companies.filter(one => !["groq", "gemini"].includes(one.id) && Accounts.able.includes(one.id) && Prefs.v[one.id + "_model"])
            ModelRow { required property var modelData; title: modelData.label; note: "Everything"; key: modelData.id + ".model"; provider: modelData.id }
        }
        ModelRow { last: true; title: "Another server"; note: "Everything"; key: "other.model"; provider: "other" }
    }
    Group {
        visible: page.more
        title: "Server addresses"; icon: "plug"; note: "Your key goes to the address you enter."
        ModelRow { title: "Groq"; key: "groq.url"; provider: "" }
        ModelRow { title: "Gemini"; key: "gemini.url"; provider: "" }
        ModelRow { last: true; title: "Ollama"; key: "ollama.url"; provider: "" }
    }
}
