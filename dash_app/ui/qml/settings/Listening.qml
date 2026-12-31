import QtQuick
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26; side: 20
    readonly property string who: Prefs.v.stt_provider
    readonly property bool here: who === "local"
    readonly property bool shared: ["groq", "gemini", "openai", "other"].includes(who)      // the same key as under AI account
    readonly property string company: Words.sttMakers[who] ?? ""
    // The one that needs no new key comes first.
    readonly property string easiest: Accounts.hints.groq ? "groq" : Accounts.hints.gemini ? "gemini" : "groq"
    readonly property bool stays: true
    function arrived() { contentY = 0; Desk.look_again(); Models.refresh() }
    function parted() { Sound.stop() }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "headphones"; width: 26; height: 26 } Txt { text: "Where to listen"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        SoundPicker { width: parent.width }
    }
    Group {
        title: "Meetings"; icon: "users"
        SettingRow { last: true; title: "Notice when a call starts"; note: "In an app or in the browser. Dash sees which one uses the microphone, not what is said."; Flip { name: "Notice when a call starts"; on: Prefs.v.calls_notice; onToggled: v => Prefs.set("calls.notice", v) } }
    }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "gauge"; width: 26; height: 26 } Txt { text: "Turning speech into text"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Cards {
            id: two
            width: parent.width; columns: 2
            ChoiceCard { width: two.share; height: two.tallest; icon: "laptop"; title: "This computer"; note: "Private and free. Works offline. English."; chosen: page.here; onPicked: Prefs.set("stt.provider", "local") }
            ChoiceCard { width: two.share; height: two.tallest; icon: "zap"; title: "A speech service"; note: "Quicker, in many languages. Needs a key."; chosen: !page.here; onPicked: if (page.here) Prefs.set("stt.provider", page.easiest) }
        }
        Cards {
            id: many
            visible: !page.here
            width: parent.width; columns: width > 640 ? 4 : 2
            Repeater {
                model: [["groq", "Groq"], ["gemini", "Gemini"], ["deepgram", "Deepgram"], ["elevenlabs", "ElevenLabs"], ["assemblyai", "AssemblyAI"], ["openai", "OpenAI"], ["mistral", "Mistral"], ["other", "Your server"]]
                ChoiceCard { required property var modelData; width: many.share; height: 60; maker: modelData[0] === "other" ? "" : modelData[0]; icon: maker ? "" : "plug"; title: modelData[1]; chosen: page.who === modelData[0]; onPicked: Prefs.set("stt.provider", modelData[0]) }
            }
        }
        Notice {
            width: parent.width; warm: true; visible: !page.here && !Accounts.stt_ready && page.shared
            problem: page.who === "other" ? { title: "Your server needs an address", fix: "Dash uses the one under AI account.", kind: "no_key" } : { title: "Add your " + page.company + " key once", fix: "Dash uses it for answers and for speech.", kind: "no_key" }
            action: page.who === "other" ? "Set it up" : "Add a key"; onActed: Window.window.open("settings.accounts")
        }
        KeyCard { visible: !page.here && !page.shared; width: parent.width; which: page.here || page.shared ? "deepgram" : page.who; title: page.company + " key"; note: Desk.mac ? "Kept in your Keychain." : "Kept in Windows Credential Manager." }
        Group {
            visible: !page.here
            title: page.company; icon: "audio-lines"
            SettingRow {
                visible: page.who !== "other" && (Accounts.stt_models[page.who] ?? []).length > 1
                title: "Model"
                Pick { name: "Speech model"; options: Accounts.stt_models[page.who] ?? []; value: Prefs.v["stt_" + page.who + "_model"] ?? ""; onPicked: id => Prefs.set("stt." + page.who + ".model", id) }
            }
            SettingRow {
                visible: page.who === "other"
                title: "Model"
                Field { width: 230; mono: true; placeholder: "whisper-1"; Component.onCompleted: text = Prefs.v.stt_other_model; onEdited: Prefs.set("stt.other.model", text) }
            }
            SettingRow {
                last: !Accounts.stt_turns; title: "Language"
                Pick {
                    name: "Language"; value: Prefs.v.stt_language; onPicked: id => Prefs.set("stt.language", id)
                    options: [["en", "English"], ["auto", "Any language"], ["ar", "Arabic"], ["zh", "Chinese"], ["nl", "Dutch"], ["fr", "French"], ["de", "German"], ["hi", "Hindi"], ["it", "Italian"], ["ja", "Japanese"], ["pt", "Portuguese"], ["es", "Spanish"], ["tr", "Turkish"], ["ur", "Urdu"]].map(one => ({ id: one[0], label: one[1] }))
                }
            }
            SettingRow { visible: Accounts.stt_turns; last: true; title: "Answer without waiting"; note: "As soon as " + page.company + " hears that a question is over."; Flip { name: "Answer without waiting"; on: Prefs.v.stt_fast_end; onToggled: v => Prefs.set("stt.fast_end", v) } }
        }
        Txt { visible: !page.here; width: parent.width; kind: "small"; text: (Accounts.stt_private ? "The sound goes to your own server" : "The sound of the call goes to " + page.company + ", which may charge for it") + ". Dash never saves it." + (Models.ready ? " If the service is away, this computer goes on." : "") }
        Cards {
            id: three
            visible: page.here
            width: parent.width; columns: 3
            Repeater {
                model: Models.speech
                ChoiceCard { required property var modelData; width: three.share; height: three.tallest; title: modelData.label; note: modelData.detail + "\n" + (modelData.ready ? "On this computer" : modelData.size); enabled: !Models.busy; chosen: Prefs.v.audio_model === modelData.id; onPicked: Prefs.set("audio.model", modelData.id) }
            }
        }
        Panel {
            visible: page.here && (Models.busy || Models.paused && !Models.problem)
            width: parent.width; pad: 16
            Column { width: parent.width; spacing: 11; Item { width: parent.width; height: 20; Txt { text: Models.busy ? "Downloading" : "Download paused"; kind: "strong" } Txt { anchors.right: parent.right; text: Models.detail; kind: "small"; font.features: { "tnum": 1 } } } Progress { width: parent.width; value: Models.progress; ink: Models.busy ? Theme.c.brand : Theme.c.faint } Fetching {} }
        }
        Notice { width: parent.width; warm: !Models.problem; visible: page.here && !Models.ready && !Models.busy && (!Models.paused || !!Models.problem); problem: Models.problem ?? { title: "Not on this computer yet", fix: Models.detail + ", once. If it is cut off, it carries on where it stopped.", kind: "no_models" }; action: Models.problem ? "Carry on" : "Download"; onActed: Models.start() }
    }
    Group {
        title: "Names and words"; icon: "type"
        SettingRow {
            readonly property int count: Prefs.v.audio_words.split(/[,;\n]/).filter(word => word.trim()).length
            title: "Words Dash should know"; note: count ? count + (count === 1 ? " word" : " words") + " in your profile" : "Names and terms it gets wrong."
            Push { small: true; text: parent.parent.count ? "Change" : "Add"; next: true; onClicked: Window.window.open("profile.words") }
        }
        SettingRow {
            title: "Hear better with my screen"; note: "Dash learns the names on it. Now and then a picture goes to " + (Accounts.local ? "your own model" : Words.makers[Prefs.v.provider] ?? "your model") + ", with your words."
            Flip { name: "Hear better with my screen"; on: Prefs.v.audio_context; onToggled: v => { Prefs.set("audio.context", v); if (v && Desk.permissions.screen === false) Desk.ask_permission("screen") } }
        }
        SettingRow { last: true; title: "Find more in my documents"; note: page.here ? "Up to 20 names, only on this computer." : "Only used when this computer listens."; Flip { name: "Find more in my documents"; on: Prefs.v.audio_learn; onToggled: v => Prefs.set("audio.learn", v) } }
    }
    Group {
        title: "Fine tuning"; icon: "sliders-horizontal"
        SettingRow { title: "Sensitivity"; note: "Higher for quiet voices."; Slide { name: "Sensitivity"; unit: "%"; value: Prefs.v.audio_sensitivity; onMoved: v => Prefs.set("audio.sensitivity", v) } }
        SettingRow { last: true; title: "Ignore unclear speech"; Slide { name: "Ignore unclear speech"; value: Prefs.v.audio_filter; onMoved: v => Prefs.set("audio.filter", v) } }
    }
}
