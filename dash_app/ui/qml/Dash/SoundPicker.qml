import QtQuick

// Where to listen, with a live meter that proves it works.
Column {
    id: root
    property bool cards: true
    spacing: 12
    function pick(source) { const was = Sound.on; if (was) Sound.stop(); Prefs.set("audio.source", source); if (source === "device" && !Prefs.v.audio_device && Desk.microphones.length) Prefs.set("audio.device", Desk.microphones[0]); if (was) Sound.start() }
    Component.onDestruction: Sound.stop()
    Row {
        width: parent.width; spacing: 12
        ChoiceCard { width: (parent.width - 12) / 2; height: Math.max(implicitHeight, other.implicitHeight); icon: "monitor"; title: "Computer sound"; note: "What this computer plays: a video call, a mock interview, a recording."; chosen: Prefs.v.audio_source === "system"; onPicked: root.pick("system") }
        ChoiceCard { id: other; width: (parent.width - 12) / 2; height: Math.max(implicitHeight, parent.children[0].implicitHeight); icon: "mic"; title: "Microphone"; note: "The room around you: a person across the table, or yourself."; chosen: Prefs.v.audio_source !== "system"; onPicked: root.pick("mic") }
    }
    Pick {
        visible: Prefs.v.audio_source !== "system"
        width: parent.width; name: "Microphone"
        value: Prefs.v.audio_source === "device" ? Prefs.v.audio_device : ""
        options: [{ id: "", label: "Whatever the system uses" }, ...Desk.microphones.map(n => ({ id: n, label: n }))]
        onPicked: id => { if (id === "") root.pick("mic"); else { Prefs.set("audio.device", id); root.pick("device") } }
    }
    Panel {
        width: parent.width; pad: 16
        Item {
            width: parent.width; height: 72
            Rectangle {
                id: line
                width: 72; height: 72; radius: 18; color: Theme.day.deep; border { width: 1; color: Theme.night.line }
                clip: true
                VoiceRing { anchors.fill: parent; radius: Sound.on ? 20 : 8; mode: !Sound.on ? "idle" : Sound.level > 0.05 ? "hearing" : "listening"; level: Sound.level; Behavior on radius { NumberAnimation { duration: Theme.ms(500); easing.type: Easing.InOutCubic } } }
            }
            Column {
                anchors { left: line.right; leftMargin: 18; right: go.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                Txt { width: parent.width; kind: "strong"; elide: Text.ElideRight; maximumLineCount: 1; text: !Sound.on ? "Check the sound" : Sound.heard ? "Dash can hear it" : "Waiting for sound" }
                Txt { width: parent.width; kind: "small"; elide: Text.ElideRight; maximumLineCount: 1; text: !Sound.on ? "Nothing is recorded." : Sound.heard ? Sound.label : Prefs.v.audio_source === "system" ? "Play any video or song." : "Say something." }
            }
            Push { id: go; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: Sound.on ? "Stop" : "Check"; icon: Sound.on ? "square" : "ear"; onClicked: Sound.on ? Sound.stop() : Sound.start() }
        }
    }
    Notice { width: parent.width; problem: Sound.problem }
}
