import QtQuick
import Dash

Scroll {
    id: page
    readonly property var turn: Live.turn
    readonly property var headline: ({ off: "Ready when you are", starting: "Getting ready", listening: "Listening", hearing: "Hearing a voice" })
    readonly property bool busy: turn?.status === "thinking" || turn?.status === "writing"
    readonly property bool talking: !!turn         // the answer matters more than the ring now
    readonly property var way: Live.problem && Live.problem.kind !== "no_models" ? Live.problem : null
    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }
    Connections { target: Live; function onAsked() { page.reveal(talk) } }

    Rise {
        width: parent.width
        Rectangle {
            id: hero
            width: parent.width; height: page.talking ? 116 : 276
            Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
            radius: 20
            color: Theme.day.deep
            border { width: 1; color: Theme.night.line }
            clip: true
            Rectangle { x: 20; y: 1; width: parent.width - 40; height: 1; color: "#3D342F" }
            VoiceRing {
                y: page.talking ? 0 : -4
                width: page.talking ? 178 : parent.width; Behavior on width { enabled: Theme.motion; NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
                height: page.talking ? parent.height : 190; radius: page.talking ? 21 : 56
                mode: ({ off: "idle", starting: "working", hearing: "hearing" })[Live.state] ?? "listening"
                level: Live.level
            }
            Column {
                anchors { left: parent.left; leftMargin: page.talking ? 178 : 28; right: act.left; rightMargin: 20; bottom: parent.bottom; bottomMargin: page.talking ? (hero.height - height) / 2 : 26 }
                spacing: 4
                Txt { text: page.headline[Live.state]; kind: "title"; color: "#F5F2F0" }
                Txt {
                    width: parent.width; maximumLineCount: 2; elide: Text.ElideRight
                    color: "#BDB3AC"
                    text: Live.heard || (Live.on ? (Live.source ? "Sound from " + Live.source : "Loading the speech files") :
                        Prefs.v.audio_source === "system" ? "It hears what this computer plays." : "Dash will listen to your microphone.")
                }
            }
            Column {
                id: act
                anchors { right: parent.right; rightMargin: 26; bottom: parent.bottom; bottomMargin: page.talking ? (hero.height - height) / 2 : 26 }
                spacing: 9
                Push {
                    anchors.right: parent.right
                    pal: Theme.night; kind: Live.on ? "plain" : "warm"
                    text: Live.on ? "Stop listening" : "Start listening"; icon: Live.on ? "square" : "play"
                    busy: Live.state === "starting"
                    enabled: Models.ready
                    onClicked: Live.toggle()
                }
                Chord { visible: !page.talking; anchors.right: parent.right; chord: Prefs.v.hotkey_listen; pal: Theme.night; struck: Desk.failed.includes("listen") }
            }
        }
    }
    Panel {
        // Answering by itself is off, so the question waits for a press.
        visible: Live.waiting
        width: parent.width; pad: 14
        Item {
            width: parent.width; height: Math.max(40, heard.height)
            Column { id: heard; x: 6; anchors.verticalCenter: parent.verticalCenter; width: parent.width - reply.width - 24; spacing: 1; Txt { text: "Dash heard a question"; kind: "small" } Txt { width: parent.width; text: Live.heard; kind: "strong"; maximumLineCount: 2; elide: Text.ElideRight } }
            Push { id: reply; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: "Answer it"; kind: "main"; next: true; onClicked: Live.ask_waiting() }
        }
    }
    Notice {
        width: parent.width; warm: true; closable: true; onClosed: Desk.forgive()
        problem: Desk.damaged.length ? { title: "Dash could not read its " + Desk.damaged.join(" and "), fix: "It started with new ones. The old file is kept in the data folder.", kind: "document" } : null
        action: "Open the folder"; onActed: Desk.open("data")
    }
    Notice { width: parent.width; problem: page.way; closable: true; onClosed: Live.dismiss(); action: "Check the sound"; onActed: Window.window.open("settings.listening") }
    Notice {
        width: parent.width; warm: true
        problem: Live.silent && Live.on ? { title: "No sound has reached Dash yet", fix: Prefs.v.audio_source === "system" ? "Play something on this computer. If the line stays flat, check where Dash listens." : "Say something. If the line stays flat, check which microphone Dash uses.", kind: "silent" } : null
        action: "Check the sound"; onActed: { Live.stop(); Window.window.open("settings.listening") }
    }
    Notice {
        width: parent.width; warm: true
        problem: Accounts.ready ? null : Prefs.v.provider === "ollama" ? { title: "Dash has not reached Ollama yet", fix: "Open Ollama, then check the connection once.", kind: "offline" } : { title: "Choose who answers", fix: "Add a key from Groq or Google. It is free and takes about two minutes.", kind: "no_key" }
        action: Prefs.v.provider === "ollama" ? "Check it" : "Add a key"; onActed: Window.window.open("settings.accounts")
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
        id: talk
        visible: !!page.turn
        Column {
            width: parent.width; spacing: 18
            topPadding: 8
            Exchange { width: parent.width; turn: page.turn; pieces: Live.pieces }
            Flow {
                visible: !page.busy
                width: parent.width; spacing: 7
                Repeater {
                    model: page.turn?.status === "done" ? ["Make it shorter", "Explain it simply", "Give an example"] : []
                    Pill { required property string modelData; text: modelData; icon: "chevron-right"; onClicked: Live.ask(modelData) }
                }
                Pill { text: "New topic"; icon: "plus"; onClicked: { Live.clear(); type.input.forceActiveFocus(); Window.window.say("New topic. Earlier answers no longer count.", "check") } }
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
                    model: [["mouse-pointer-2", "Selected text", "Select a question or an error first.", "text"], ["crop", "Part of the screen", "Drag a box around code or a diagram.", "region"], ["panel-top", "The answer window", "Show or hide your answers.", "hide"]]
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
