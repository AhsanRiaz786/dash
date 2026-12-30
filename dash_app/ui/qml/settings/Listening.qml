import QtQuick
import Dash

Scroll {
    lead: 16; spacing: 26
    Component.onCompleted: { Desk.look_again(); Models.refresh() }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "headphones"; width: 22; height: 22; radius: 7 } Txt { text: "Where to listen"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        SoundPicker { width: parent.width }
    }
    Column {
        width: parent.width; spacing: 12
        Row { spacing: 9; Chip { name: "gauge"; width: 22; height: 22; radius: 7 } Txt { text: "Turning speech into text"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Txt { width: parent.width; kind: "small"; text: "This happens on your computer. Sound is never sent anywhere and never saved. English only for now." }
        Cards {
            id: three
            width: parent.width; columns: 3
            Repeater {
                model: Models.speech
                ChoiceCard { required property var modelData; width: three.share; height: three.tallest; title: modelData.label; note: modelData.detail + "\n" + (modelData.ready ? "On this computer" : modelData.size); enabled: !Models.busy; chosen: Prefs.v.audio_model === modelData.id; onPicked: Prefs.set("audio.model", modelData.id) }
            }
        }
        Panel {
            visible: Models.busy || Models.paused && !Models.problem
            width: parent.width; pad: 16
            Column { width: parent.width; spacing: 11; Item { width: parent.width; height: 20; Txt { text: Models.busy ? "Downloading" : "Download paused"; kind: "strong" } Txt { anchors.right: parent.right; text: Models.detail; kind: "small"; font.features: { "tnum": 1 } } } Progress { width: parent.width; value: Models.progress; ink: Models.busy ? Theme.c.brand : Theme.c.faint } Fetching {} }
        }
        Notice { width: parent.width; warm: !Models.problem; visible: !Models.ready && !Models.busy && (!Models.paused || !!Models.problem); problem: Models.problem ?? { title: "Not on this computer yet", fix: Models.detail + ", once. If it is cut off, it carries on where it stopped.", kind: "no_models" }; action: Models.problem ? "Carry on" : "Download"; onActed: Models.start() }
    }
    Group {
        title: "Names and words"; icon: "type"
        SettingRow {
            below: true; title: "Words Dash should know"; note: "People, products and terms that come up. Put a comma between them. They stay on this computer."
            Area {
                width: parent.width; least: 72; name: "Words Dash should know"; placeholder: "For example: Okonkwo, Nordhavn, apixaban, Q4 forecast"
                Component.onCompleted: text = Prefs.v.audio_words
                onEdited: save.restart()
                Component.onDestruction: if (text !== Prefs.v.audio_words) Prefs.set("audio.words", text)
                Timer { id: save; interval: 500; onTriggered: Prefs.set("audio.words", parent.text) }
            }
        }
        SettingRow { last: true; title: "Find more in my documents"; note: "Dash picks up to 20 names from your documents and About you, to spell them right. Also only on this computer."; Flip { name: "Find more in my documents"; on: Prefs.v.audio_learn; onToggled: v => Prefs.set("audio.learn", v) } }
    }
    Group {
        title: "Fine tuning"; icon: "sliders-horizontal"
        SettingRow { title: "Sensitivity"; note: "Raise it for quiet voices, lower it in a noisy room."; Slide { name: "Sensitivity"; unit: "%"; value: Prefs.v.audio_sensitivity; onMoved: v => Prefs.set("audio.sensitivity", v) } }
        SettingRow { last: true; title: "Ignore unclear speech"; note: "Higher drops more of what Dash is unsure it heard."; Slide { name: "Ignore unclear speech"; value: Prefs.v.audio_filter; onMoved: v => Prefs.set("audio.filter", v) } }
    }
}
