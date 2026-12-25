import QtQuick

// Where to listen, with a live meter that proves it works.
Column {
    id: root
    property bool big: false        // the first run gives the check more room
    spacing: 12
    function pick(source) { const was = Sound.on; if (was) Sound.stop(); Prefs.set("audio.source", source); if (source === "device" && !Prefs.v.audio_device && Desk.microphones.length) Prefs.set("audio.device", Desk.microphones[0]); if (was) Sound.start() }
    Component.onDestruction: Sound.stop()
    Cards {
        id: two
        width: parent.width; columns: 2
        ChoiceCard { width: two.share; height: two.tallest; icon: "monitor"; title: "Computer sound"; note: "What this computer plays: a video call, a lesson, a recording."; chosen: Prefs.v.audio_source === "system"; onPicked: root.pick("system") }
        ChoiceCard { width: two.share; height: two.tallest; icon: "mic"; title: "Microphone"; note: "The room around you: a person across the table, or yourself."; chosen: Prefs.v.audio_source !== "system"; onPicked: root.pick("mic") }
    }
    Pick {
        visible: Prefs.v.audio_source !== "system"
        width: parent.width; name: "Microphone"
        value: Prefs.v.audio_source === "device" ? Prefs.v.audio_device : ""
        options: [{ id: "", label: "Whatever the system uses" }, ...Desk.microphones.map(n => ({ id: n, label: n }))]
        onPicked: id => { if (id === "") root.pick("mic"); else { Prefs.set("audio.device", id); root.pick("device") } }
    }
    readonly property bool system: Prefs.v.audio_source === "system"
    Rectangle {
        id: stage
        width: parent.width; height: root.big ? 232 : 104; radius: root.big ? 20 : Theme.radius
        color: Theme.c.hero; border { width: 1; color: Theme.c.heroLine }
        clip: true
        VoiceRing {
            x: root.big ? 0 : 18; y: root.big ? 0 : 16
            width: root.big ? parent.width : 72; height: root.big ? 146 : 72; radius: Sound.on ? (root.big ? 42 : 20) : (root.big ? 30 : 8)
            mode: !Sound.on ? "idle" : Sound.level > 0.05 ? "hearing" : "listening"; level: Sound.level
            Behavior on radius { NumberAnimation { duration: Theme.ms(500); easing.type: Easing.InOutCubic } }
        }
        Column {
            anchors { left: parent.left; leftMargin: root.big ? 24 : 106; right: go.left; rightMargin: 14; bottom: parent.bottom; bottomMargin: root.big ? 22 : (parent.height - height) / 2 }
            spacing: 2
            Txt { width: parent.width; kind: root.big ? "heading" : "strong"; color: Theme.c.heroInk; elide: Text.ElideRight; maximumLineCount: 1; text: Sound.heard ? "Dash can hear it" : Sound.quiet ? "Nothing heard yet" : Sound.on ? "Listening for a sound" : "Try it now" }
            Txt {
                width: parent.width; kind: "small"; color: Theme.c.heroSoft; elide: Text.ElideRight; maximumLineCount: 2
                text: Sound.heard ? (Sound.on && Sound.label ? "Through " + Sound.label + "." : "You are ready to go on.")
                    : Sound.quiet ? (root.system ? "Turn the volume up and play a video. Headphones are fine." : "Move closer, or choose another microphone above.")
                    : root.system ? "Play any video or song. Nothing is recorded." : "Say a few words. Nothing is recorded."
            }
        }
        Push { id: go; pal: Theme.night; kind: root.big && !Sound.on && !Sound.heard ? "warm" : "plain"; anchors { right: parent.right; rightMargin: root.big ? 24 : 18; bottom: parent.bottom; bottomMargin: root.big ? 22 : (parent.height - height) / 2 } text: Sound.on ? "Stop" : Sound.heard ? "Check again" : "Check the sound"; icon: Sound.on ? "square" : Sound.heard ? "refresh-cw" : "ear"; onClicked: Sound.on ? Sound.stop() : Sound.start() }
    }
    Notice { width: parent.width; problem: Sound.problem }
}
