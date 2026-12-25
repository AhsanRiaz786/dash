import QtQuick
import Dash

Scroll {
    id: page
    readonly property var turn: Live.turn
    readonly property var headline: ({ off: "Ready when you are", starting: "Getting ready", listening: "Listening", hearing: "Hearing a voice" })
    readonly property bool busy: turn?.status === "thinking" || turn?.status === "writing"
    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }

    Rise {
        width: parent.width
        Rectangle {
            id: hero
            width: parent.width; height: 276
            radius: 20
            color: Theme.day.deep
            border { width: 1; color: Theme.night.line }
            clip: true
            Rectangle { x: 20; y: 1; width: parent.width - 40; height: 1; color: "#3D342F" }
            VoiceRing {
                anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: -4 }
                width: parent.width; height: 190; radius: 56
                mode: ({ off: "idle", starting: "working", hearing: "hearing" })[Live.state] ?? "listening"
                level: Live.level
            }
            Column {
                anchors { left: parent.left; leftMargin: 28; right: act.left; rightMargin: 20; bottom: parent.bottom; bottomMargin: 26 }
                spacing: 4
                Txt { text: page.headline[Live.state]; kind: "title"; color: "#F5F2F0" }
                Txt {
                    width: parent.width; maximumLineCount: 2; elide: Text.ElideRight
                    color: "#BDB3AC"
                    text: Live.heard || (Live.on ? (Live.source ? "Sound from " + Live.source : "Loading the speech files") :
                        Prefs.v.audio_source === "system" ? "Dash will listen to what this computer plays." : "Dash will listen to your microphone.")
                }
            }
            Column {
                id: act
                anchors { right: parent.right; rightMargin: 26; bottom: parent.bottom; bottomMargin: 26 }
                spacing: 9
                Push {
                    anchors.right: parent.right
                    pal: Theme.night; kind: Live.on ? "plain" : "warm"
                    text: Live.on ? "Stop listening" : "Start listening"; icon: Live.on ? "square" : "play"
                    busy: Live.state === "starting"
                    enabled: Models.ready
                    onClicked: Live.toggle()
                }
                Chord { anchors.right: parent.right; chord: Prefs.v.hotkey_listen; pal: Theme.night; struck: Desk.failed.includes("listen") }
            }
        }
    }
    Notice { width: parent.width; problem: Live.problem; closable: true; onClosed: Live.dismiss(); action: Live.problem?.kind === "no_models" ? "Get them" : "Audio settings"; onActed: Window.window.open("settings.listening") }
    Notice {
        width: parent.width; warm: true
        problem: Accounts.ready ? null : { title: "Add a key so Dash can answer", fix: "It is free to create and takes about a minute.", kind: "no_key" }
        action: "Add a key"; onActed: Window.window.open("settings.accounts")
    }
    Notice {
        width: parent.width; warm: true
        problem: Models.ready ? null : Models.problem ? Models.problem : { title: Models.busy ? "Downloading the speech files" : "Dash needs its speech files", fix: Models.busy ? Models.detail : "One download of " + Models.detail + ". After that, speech is turned into text on this computer.", kind: "no_models" }
        action: Models.busy ? "" : "Download"; onActed: Models.start()
    }
    FirstTime { id: guide; width: parent.width; visible: wanted }
    Rise {
        width: parent.width; order: 1
        Composer {
            id: type
            width: parent.width
            placeholder: page.turn ? "Ask a follow-up question" : "Or type a question"
            working: page.busy
            onSent: page.send()
            onStopped: Live.cancel()
        }
    }
    Rise {
        width: parent.width; order: 2
        visible: !!page.turn
        Column {
            width: parent.width; spacing: 18
            topPadding: 8
            Exchange { width: parent.width; turn: page.turn; pieces: Live.pieces }
            Flow {
                visible: page.turn?.status === "done"
                width: parent.width; spacing: 7
                Repeater {
                    model: ["Make it shorter", "Explain it simply", "Give an example"]
                    Pill { required property string modelData; text: modelData; icon: "chevron-right"; onClicked: Live.ask(modelData) }
                }
            }
        }
    }
    Rise {
        width: parent.width; order: 3
        visible: !page.turn && !guide.wanted
        Column {
            width: parent.width; spacing: 12
            Txt { text: "From any app"; kind: "heading" }
            Row {
                id: three
                property real tallest: 0     // all three as tall as the wordiest
                width: parent.width; spacing: 12
                Repeater {
                    model: [["mouse-pointer-2", "Selected text", "Select a question or an error first.", "text"], ["crop", "Part of the screen", "Drag a box around code or a diagram.", "region"], ["panel-top", "The overlay", "Show or hide the answers.", "hide"]]
                    Panel {
                        id: way
                        required property var modelData
                        width: (three.width - 24) / 3; pad: 18; implicitHeight: Math.max(172, three.tallest)
                        Column {
                            width: parent.width; spacing: 9
                            onHeightChanged: three.tallest = Math.max(three.tallest, height + 78)
                            Chip { name: way.modelData[0] }
                            Txt { text: way.modelData[1]; kind: "strong" }
                            Txt { width: parent.width; text: way.modelData[2]; kind: "small" }
                        }
                        Chord { anchors.bottom: parent.bottom; chord: Prefs.v["hotkey_" + way.modelData[3]]; struck: Desk.failed.includes(way.modelData[3]) }
                    }
                }
            }
        }
    }
}
