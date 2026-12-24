import QtQuick
import Dash

Scroll {
    id: page
    readonly property var turn: Live.turn
    readonly property var headline: ({ off: "Ready when you are", starting: "Getting ready", listening: "Listening", hearing: "Hearing a voice" })
    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }

    Rise {
        width: parent.width
        Rectangle {
            id: hero
            width: parent.width; height: 262
            radius: 20
            color: Theme.day.deep
            border { width: 1; color: Theme.night.line }
            clip: true
            Rectangle { x: 20; y: 1; width: parent.width - 40; height: 1; color: "#2B4C53" }
            Voice {
                anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 34 }
                width: Math.min(parent.width - 90, 520); height: 84
                bars: 41; thick: 4
                level: Live.level; open: Live.on; busy: Live.state === "starting"
                ink: "#7FD1C7"
            }
            Column {
                anchors { left: parent.left; leftMargin: 28; right: act.left; rightMargin: 20; bottom: parent.bottom; bottomMargin: 26 }
                spacing: 4
                Txt { text: page.headline[Live.state]; kind: "title"; color: "#EFF3F2" }
                Txt {
                    width: parent.width; maximumLineCount: 2; elide: Text.ElideRight
                    color: "#A9C0BF"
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
        Row {
            width: parent.width; spacing: 10
            Field {
                id: type
                width: parent.width - send.width - 10
                placeholder: "Or type a question"; icon: "pencil"
                onAccepted: page.send()
            }
            Push { id: send; text: "Ask"; icon: "corner-down-left"; height: 42; enabled: type.text.trim() !== ""; onClicked: page.send() }
        }
    }
    Rise {
        width: parent.width; order: 2
        visible: !!page.turn
        Panel {
            width: parent.width
            Column {
                width: parent.width
                spacing: 12
                Item {
                    width: parent.width; height: 30
                    Chip { id: chip; name: ({ voice: "audio-lines", text: "mouse-pointer-2", screen: "scan" })[page.turn?.source] ?? "audio-lines"; anchors.verticalCenter: parent.verticalCenter }
                    Txt {
                        anchors { left: chip.right; leftMargin: 11; right: tools.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                        text: page.turn?.question ?? ""; kind: "strong"; maximumLineCount: 1; elide: Text.ElideRight
                    }
                    Row {
                        id: tools
                        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                        spacing: 2
                        Tag { visible: page.turn?.status === "done"; tone: "quiet"; text: (page.turn?.provider ?? "").replace(/^./, c => c.toUpperCase()) + ", " + (page.turn?.seconds ?? 0) + " s"; anchors.verticalCenter: parent.verticalCenter }
                        Item { width: 6; height: 1 }
                        IconPush { visible: Live.count > 1; icon: "chevron-left"; hint: "Earlier answer"; size: 30; enabled: Live.index > 0; onClicked: Live.move(-1) }
                        IconPush { visible: Live.count > 1; icon: "chevron-right"; hint: "Later answer"; size: 30; enabled: Live.index < Live.count - 1; onClicked: Live.move(1) }
                        CopyPush { visible: page.turn?.status === "done"; value: page.turn?.text ?? "" }
                    }
                }
                Column {
                    visible: page.turn?.status === "thinking"
                    width: parent.width; spacing: 10
                    Repeater { model: [0.95, 0.88, 0.5]; Bone { required property real modelData; width: parent.width * modelData } }
                }
                Answer { width: parent.width; pieces: Live.pieces }
                Notice { width: parent.width; problem: page.turn?.status === "failed" ? page.turn.problem : null; action: "Ask again"; onActed: Live.again() }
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
                width: parent.width; spacing: 12
                Repeater {
                    model: [["mouse-pointer-2", "Selected text", "Select a question or an error first.", "text"], ["crop", "Part of the screen", "Drag a box around code or a diagram.", "region"], ["panel-top", "The overlay", "Show or hide the answers.", "hide"]]
                    Panel {
                        id: way
                        required property var modelData
                        width: (three.width - 24) / 3; pad: 18; implicitHeight: 172
                        Column {
                            width: parent.width; spacing: 9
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
