import QtQuick
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26
    Component.onCompleted: { Desk.look_again(); Models.refresh() }
    readonly property string sttId: Prefs.v.stt_provider
    readonly property bool isLocal: sttId === "local"
    readonly property bool isShared: ["groq", "gemini", "other"].includes(sttId)
    readonly property bool hasKey: (Accounts.hints[sttId] ?? "") !== "" || (sttId === "groq" && (Accounts.hints.groq_backup ?? "") !== "")
    readonly property var providersList: [
        { id: "local", title: "On this computer", note: "Private, offline", icon: "laptop", maker: "" },
        { id: "groq", title: "Groq", note: "Ultra-fast Whisper REST", icon: "", maker: "groq" },
        { id: "gemini", title: "Gemini", note: "Live streaming + smart text", icon: "", maker: "gemini" },
        { id: "elevenlabs", title: "ElevenLabs", note: "Scribe live + resume", icon: "audio-lines", maker: "" },
        { id: "deepgram", title: "Deepgram", note: "Flux & Nova-3 binary", icon: "zap", maker: "" },
        { id: "assemblyai", title: "AssemblyAI", note: "Low-latency turn stream", icon: "mic", maker: "" },
        { id: "openai", title: "OpenAI", note: "GA realtime 24 kHz", icon: "ear", maker: "" },
        { id: "mistral", title: "Mistral", note: "Voxtral realtime", icon: "cpu", maker: "" },
        { id: "other", title: "Custom server", note: "OpenAI-compatible REST", icon: "plug", maker: "" }
    ]
    readonly property var languages: [
        { id: "en", label: "English", note: "Lowest latency" },
        { id: "auto", label: "Auto-detect", note: "Multilingual sessions" },
        { id: "es", label: "Spanish", note: "" },
        { id: "fr", label: "French", note: "" },
        { id: "de", label: "German", note: "" },
        { id: "ur", label: "Urdu", note: "" },
        { id: "hi", label: "Hindi", note: "" },
        { id: "ar", label: "Arabic", note: "" },
        { id: "zh", label: "Chinese", note: "" },
        { id: "ja", label: "Japanese", note: "" },
        { id: "pt", label: "Portuguese", note: "" }
    ]
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "headphones"; width: 22; height: 22; radius: 7 } Txt { text: "Where to listen"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        SoundPicker { width: parent.width }
    }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "gauge"; width: 22; height: 22; radius: 7 } Txt { text: "Turning speech into text"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Txt {
            width: parent.width; kind: "small"
            text: page.isLocal
                ? "This happens on your computer. Sound is never sent anywhere and never saved. English only for now."
                : Accounts.stt_private
                    ? "Sound goes only to " + Words.sttMakers[page.sttId] + " on your own computer or network. Nothing leaves it."
                    : "Sound streams directly to " + Words.sttMakers[page.sttId] + " for low-latency transcription. Audio is never saved on disk."
        }
        Cards {
            id: picker
            width: parent.width; columns: 3
            Repeater {
                model: page.providersList
                ChoiceCard {
                    required property var modelData
                    width: picker.share; height: picker.tallest
                    title: modelData.title; note: modelData.note
                    icon: modelData.icon; maker: modelData.maker
                    chosen: page.sttId === modelData.id
                    onPicked: Prefs.set("stt.provider", modelData.id)
                }
            }
        }
        Cards {
            id: three
            visible: page.isLocal
            width: parent.width; columns: 3
            Repeater {
                model: Models.speech
                ChoiceCard { required property var modelData; width: three.share; height: three.tallest; title: modelData.label; note: modelData.detail + "\n" + (modelData.ready ? "On this computer" : modelData.size); enabled: !Models.busy; chosen: Prefs.v.audio_model === modelData.id; onPicked: Prefs.set("audio.model", modelData.id) }
            }
        }
        Panel {
            visible: page.isLocal && (Models.busy || Models.paused && !Models.problem)
            width: parent.width; pad: 16
            Column { width: parent.width; spacing: 11; Item { width: parent.width; height: 20; Txt { text: Models.busy ? "Downloading" : "Download paused"; kind: "strong" } Txt { anchors.right: parent.right; text: Models.detail; kind: "small"; font.features: { "tnum": 1 } } } Progress { width: parent.width; value: Models.progress; ink: Models.busy ? Theme.c.brand : Theme.c.faint } Fetching {} }
        }
        Notice { width: parent.width; warm: !Models.problem; visible: page.isLocal && !Models.ready && !Models.busy && (!Models.paused || !!Models.problem); problem: Models.problem ?? { title: "Not on this computer yet", fix: Models.detail + ", once. If it is cut off, it carries on where it stopped.", kind: "no_models" }; action: Models.problem ? "Carry on" : "Download"; onActed: Models.start() }
    }
    Group {
        visible: !page.isLocal
        title: (Words.sttMakers[page.sttId] ?? "Speech") + " speech"; icon: "audio-lines"
        SettingRow {
            visible: page.sttId !== "other"
            title: "Model"; note: "Choose the fastest live model or higher accuracy."
            Pick {
                name: "Speech model"
                options: Accounts.stt_models[page.sttId] ?? []
                value: Prefs.v["stt_" + page.sttId + "_model"] ?? ""
                onPicked: id => Prefs.set("stt." + page.sttId + ".model", id)
            }
        }
        SettingRow {
            visible: page.sttId === "other"
            below: true
            title: "Speech model name"; note: "Uses the server address and key configured in AI account."
            Field {
                width: parent.width; mono: true; icon: "cpu"; placeholder: "whisper-1"
                Component.onCompleted: text = Prefs.v.stt_other_model
                onEdited: Prefs.set("stt.other.model", text)
            }
        }
        SettingRow {
            title: "Language"; note: "Set a language for fastest results, or auto-detect for mixed speech."
            Pick {
                name: "Speech language"
                options: page.languages
                value: Prefs.v.stt_language
                onPicked: id => Prefs.set("stt.language", id)
            }
        }
        SettingRow {
            visible: page.sttId === "gemini"
            title: "Smart punctuation"; note: "Cleans filler words and formats technical terms while streaming."
            Flip { name: "Smart punctuation"; on: Prefs.v.stt_gemini_smart; onToggled: v => Prefs.set("stt.gemini.smart", v) }
        }
        SettingRow {
            visible: page.isShared
            last: true
            title: page.sttId === "other" ? "Shared server key" : "Shared " + (Words.sttMakers[page.sttId] ?? "") + " key"
            note: page.sttId === "other" ? "Uses your custom server address and key from AI account." : page.hasKey ? "Ready — reusing the key saved under AI account." : "Add a key under AI account to start listening."
            Push { small: true; text: page.hasKey ? "Open AI account" : "Add a key"; icon: "key-round"; onClicked: Window.window.open("settings.accounts") }
        }
        Item {
            visible: !page.isShared
            width: parent ? parent.width : 0
            implicitHeight: visible ? sttKeyCard.implicitHeight + 16 : 0
            KeyCard {
                id: sttKeyCard
                y: 8; width: parent.width; bare: true; wide: true
                which: page.isShared || page.isLocal ? "elevenlabs" : page.sttId
                title: (Words.sttMakers[page.sttId] ?? "") + " key"
                note: "Checked once before saving and kept in " + (Desk.mac ? "your Keychain." : "Windows Credential Manager.")
            }
        }
    }
    Group {
        title: "Fine tuning"; icon: "sliders-horizontal"
        SettingRow { title: "Sensitivity"; note: "Raise it for quiet voices, lower it in a noisy room."; Slide { name: "Sensitivity"; unit: "%"; value: Prefs.v.audio_sensitivity; onMoved: v => Prefs.set("audio.sensitivity", v) } }
        SettingRow { visible: !page.isLocal; title: "Instant turn endings"; note: "Send questions as soon as the speech stream marks a finished turn."; Flip { name: "Instant turn endings"; on: Prefs.v.stt_fast_end; onToggled: v => Prefs.set("stt.fast_end", v) } }
        SettingRow { visible: !page.isLocal; title: "Pre-warm notes early"; note: "Look up matching documents on eager turn signals before the turn ends."; Flip { name: "Pre-warm notes early"; on: Prefs.v.stt_eager; onToggled: v => Prefs.set("stt.eager", v) } }
        SettingRow { last: true; title: "Ignore unclear speech"; note: "Higher drops more of what Dash is unsure it heard."; Slide { name: "Ignore unclear speech"; value: Prefs.v.audio_filter; onMoved: v => Prefs.set("audio.filter", v) } }
    }
}
