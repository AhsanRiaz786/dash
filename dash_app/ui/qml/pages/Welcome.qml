import QtQuick
import QtQuick.Dialogs
import Dash

// The first run, one thing at a time. It remembers the step, so it can be left and picked up.
Item {
    id: root
    readonly property var steps: ["Hello", "Answers", "Sound", "About you", "Controls", "Try it"]
    property int step: Math.min(Prefs.v.app_welcome_step, steps.length - 1)
    property int direction: 1
    property bool imported: false
    readonly property bool slim: width < 940
    function go(to) { direction = to > step ? 1 : -1; Prefs.set("app.welcome_step", to); step = to }
    function finish() {
        // People who bring settings from an earlier Dash see what changed. New people don't.
        if (!imported) Prefs.set("app.seen_edition", Desk.edition)
        Window.window.page = "session"
        Prefs.set("app.welcome_step", 0)
        Prefs.set("app.welcomed", true)  // closes this page, so it comes last
    }
    readonly property bool passed: step !== 1 || Accounts.ready
    Component.onCompleted: { if (step > 0 && !Models.ready) Models.start(); lead() }
    readonly property bool short_: height < 680
    readonly property int size: Math.round(Models.megabytes)
    onStepChanged: { if (step === 1 && !Models.ready && !Models.busy) Models.start(); Sound.stop(); Window.window.hush(); lead() }
    Component.onDestruction: if (Window.window) Window.window.inset = 0
    // Enter goes on, without a frame around the button for people who use the mouse.
    readonly property string spot: ["hello", "answers", "sound", "about you", "controls", "try it"][step]
    function lead() { Window.window.lastPress = Date.now(); forward.forceActiveFocus() }
    Binding { target: root.Window.window; property: "inset"; value: aside.width }

    Rectangle {
        id: aside
        width: root.slim ? 200 : 300; height: parent.height
        color: Theme.day.deep
        Row { x: 26; y: 26; spacing: 10; Mark { size: 40 } Txt { text: "Dash"; kind: "title"; font.pixelSize: 24; color: "#F5F2F0"; anchors.verticalCenter: parent.verticalCenter } }
        Item {
            x: 30; y: 112; width: parent.width - 60; height: root.steps.length * 40
            Rectangle {
                // One dash slides down as you go.
                x: 0; y: root.step * 40 + 10; width: 3; height: 20; radius: 1.5; color: "#FF6A2B"
                Behavior on y { enabled: Theme.motion; SpringAnimation { spring: 4; damping: 0.36; mass: 0.7 } }
            }
            Repeater {
                model: root.steps
                Item {
                    id: stop
                    required property string modelData
                    required property int index
                    readonly property bool done: index < root.step
                    y: index * 40; width: parent.width; height: 40
                    activeFocusOnTab: done
                    Accessible.role: Accessible.Button
                    Accessible.name: "Step " + (index + 1) + ", " + modelData + (later ? ", left for later" : done ? ", done" : index === root.step ? ", current" : "")
                    Keys.onReturnPressed: if (done) root.go(index)
                    FocusRing { target: stop; radius: 9; pal: Theme.night }
                    Txt { x: 17; anchors.verticalCenter: parent.verticalCenter; text: stop.modelData; kind: "strong"; font.weight: Font.Medium; color: stop.index === root.step ? "#F5F2F0" : stop.done ? "#BDB3AC" : "#8C807A"; Behavior on color { ColorAnimation { duration: Theme.ms(220) } } }
                    readonly property bool later: done && (index === 1 && !Accounts.ready || index === 3 && Docs.items.length + Docs.waiting.length === 0 && !Prefs.v.profile_about)
                    Txt { visible: stop.later; anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } text: "Later"; kind: "label"; color: "#8C807A"; wrapMode: Text.NoWrap }
                    Icon { visible: stop.done && !stop.later; anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } name: "check"; size: 15; color: "#FF8A57" }
                    MouseArea { anchors.fill: parent; enabled: stop.done; cursorShape: Qt.PointingHandCursor; onClicked: root.go(stop.index) }
                }
            }
        }
        Puff {
            // Stays with you through every step and reacts to what happens there.
            id: guide
            readonly property real room: files.y - 372
            readonly property bool waiting: ["thinking", "writing"].includes(Live.turn?.status)
            property string moment: ""      // a short reaction before it settles again
            visible: room > 84; looks: false
            size: Math.min(root.slim ? 132 : 176, room)
            x: (parent.width - width) / 2 - size * 0.05; y: 356 + (room - size) / 2
            level: Sound.level
            mode: moment || (root.step === 1 ? (Accounts.testing ? "thinking" : "idle") : root.step === 2 ? (Sound.on ? "listening" : "idle")
                : root.step === 3 ? (Docs.busy ? "thinking" : "idle") : root.step === 5 ? (Live.turn?.status === "writing" ? "answering" : waiting ? "thinking" : "idle") : "idle")
            function react(mood) { moment = mood; settle.restart() }
            Timer { id: settle; interval: 2400; onTriggered: guide.moment = "" }
            Connections { target: root; function onStepChanged() { guide.moment = ""; guide.dash() } }
            Connections { target: Accounts; function onTested(name, ok, detail) { guide.react(ok ? "success" : "worried") } }
            Connections { target: Sound; property bool was: false; function onChanged() { if (Sound.heard && !was) guide.react("success"); was = Sound.heard } }
            Connections { target: Docs; property int was: Docs.items.length; function onChanged() { if (Docs.items.length > was) guide.react("success"); was = Docs.items.length } }
            Connections { target: Live; enabled: root.step === 5; function onAnswered() { guide.react(Live.turn?.status === "done" ? "success" : "worried") } }
        }
        Column {
            id: files
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 30 }
            spacing: 9
            visible: root.step > 0
            Txt { width: parent.width; kind: "label"; color: "#BDB3AC"; text: Models.ready ? "Speech files are ready" : Models.busy ? "Getting speech files" : "Speech files stopped" }
            Progress { visible: !Models.ready; width: parent.width; value: Models.progress; ink: "#FF6A2B"; track: Theme.night.line }
            Txt { visible: !Models.ready; width: parent.width; kind: "small"; color: "#A59A93"; font.features: { "tnum": 1 } text: Models.busy ? Models.detail + ". You can carry on." : Models.problem?.title ?? "" }
            Push { visible: !Models.ready && !Models.busy; small: true; pal: Theme.night; text: "Try again"; icon: "refresh-cw"; onClicked: Models.start() }
        }
    }
    Push { z: 5; anchors { right: parent.right; top: parent.top; margins: 16 } small: true; kind: "ghost"; text: "Report a problem"; icon: "bug"; onClicked: Window.window.feedback("problem") }
    Item {
        id: right
        anchors { left: aside.right; right: parent.right; top: parent.top; bottom: foot.top }
        clip: true
        Loader {
            id: view
            width: parent.width; height: parent.height
            sourceComponent: [hello, answers, sound, you, controls, trying][root.step]
            onLoaded: if (Theme.motion) enter.restart()
            ParallelAnimation {
                id: enter
                NumberAnimation { target: view; property: "opacity"; from: 0; to: 1; duration: 260; easing.type: Easing.OutCubic }
                NumberAnimation { target: view; property: "x"; from: 34 * root.direction; to: 0; duration: 420; easing.type: Easing.OutCubic }
            }
        }
    }
    Item {
        id: foot
        anchors { left: aside.right; right: parent.right; bottom: parent.bottom }
        height: 78
        Rectangle { width: parent.width; height: 1; color: Theme.c.line }
        Push { visible: root.step > 0; x: 23; anchors.verticalCenter: parent.verticalCenter; text: "Back"; kind: "ghost"; icon: "chevron-left"; onClicked: root.go(root.step - 1) }
        Row {
            anchors { right: parent.right; rightMargin: 40; verticalCenter: parent.verticalCenter }
            spacing: 9
            Push { visible: (root.step === 1 && !root.passed) || root.step === 3 && Docs.items.length + Docs.waiting.length === 0 && !Docs.busy; text: root.step === 1 ? "Do this later" : "Add them later"; kind: "ghost"; onClicked: root.go(root.step + 1) }
            Push {
                id: forward
                kind: "main"; next: true
                text: root.step === 0 ? "Set up Dash" : root.step === root.steps.length - 1 ? "Open Dash" : "Continue"
                enabled: root.passed
                onClicked: root.step === root.steps.length - 1 ? root.finish() : root.go(root.step + 1)
            }
        }
    }

    component Head: Column {
        property alias title: one.text
        property alias note: two.text
        width: parent.width; spacing: 6
        Txt { id: one; width: parent.width; kind: "display"; font.pixelSize: 31 }
        Txt { id: two; width: parent.width; color: Theme.c.soft; font.pixelSize: 15 }
    }

    Component {
        id: hello
        Scroll {
            side: 40; lead: root.short_ ? 26 : root.height < 800 ? 32 : 46; most: 600; spacing: root.short_ ? 12 : root.height < 800 ? 16 : 20
            FileDialog { id: env; title: "Choose your old settings file"; nameFilters: ["Settings (.env *.env *.txt)", "Everything (*)"]; onAccepted: { const f = Accounts.preview_env(selectedFile); if (f.ok && f.keys + f.settings > 0) { const all = Accounts.apply_env(); root.imported = true; Window.window.say(all ? "Brought in " + (f.keys + f.settings) + " settings" : "Your settings are in, but not your keys. Add them in the next step.", all ? "check" : "triangle-alert") } else Window.window.say("Dash found nothing to use in that file", "triangle-alert") } }
            Rectangle {
                clip: true
                width: parent.width; height: root.short_ ? 72 : root.height < 800 ? 132 : 164; radius: 20
                color: Theme.day.deep; border { width: 1; color: Theme.night.line }
                VoiceRing {
                    id: line
                    anchors.fill: parent; radius: root.short_ ? 17 : root.height < 800 ? 38 : 48
                    // Plays once: the line opens, hears a voice, and settles.
                    property int beat: 0
                    mode: beat < 8 || beat > 74 ? "idle" : beat < 20 || beat > 58 ? "listening" : "hearing"
                    level: 0.38 + 0.5 * Math.abs(Math.sin(beat * 0.5) * Math.sin(beat * 0.19))
                    Timer { interval: 70; repeat: true; running: Theme.motion && line.beat < 76; onTriggered: line.beat++ }
                }
            }
            Head { title: "Say it better, with a little help"; note: "Dash hears a question, looks in your notes, and shows an answer to put in your own words." }
            Column {
                width: parent.width; spacing: 2
                Repeater {
                    model: [["messages-square", "Practise", "Answer real interview questions and see what to improve."], ["users", "Meetings and classes", "Keep up when a term or a question catches you out."], ["laptop", "Mock interviews", "Dash asks, you answer, and feedback comes at the end."]]
                    Rise {
                        id: use
                        required property var modelData
                        required property int index
                        width: parent.width; order: 3 + index
                        Item {
                            width: use.width; height: root.short_ ? 44 : 56
                            Chip { id: chip; name: use.modelData[0]; anchors.verticalCenter: parent.verticalCenter; width: 34; height: 34; radius: 10 }
                            Column { anchors { left: chip.right; leftMargin: 14; right: parent.right; verticalCenter: parent.verticalCenter } Txt { text: use.modelData[1]; kind: "strong" } Txt { width: parent.width; text: use.modelData[2]; kind: "small" } }
                        }
                    }
                }
            }
            Notice { width: parent.width; warm: true; problem: ({ title: "Ask before you use it live", fix: "Many interviews and exams do not allow help, and some places require everyone's consent to be listened to. Follow their rules and the law where you are.", kind: "info" }) }
            Txt { width: parent.width; kind: "small"; text: Models.ready ? "Dash understands English only for now." : "Next, Dash downloads its speech files once: " + root.size + " MB. It understands English only for now." }
            Push { x: -12; small: true; kind: "ghost"; text: root.imported ? "Settings brought in" : "I used Dash before: bring my settings"; icon: root.imported ? "check" : "folder"; enabled: !root.imported; onClicked: env.open() }
        }
    }
    Component {
        id: answers
        Scroll {
            id: choose
            side: 40; lead: root.short_ ? 22 : 46; most: 600; spacing: root.short_ ? 11 : 16
            Head { title: "Who should answer?"; note: "Pick whose AI writes your answers. It runs on your own account with them." }
            Item { width: 1; height: 2 }
            Cards {
                id: four
                width: parent.width; columns: 2
                Repeater {
                    model: [["groq", "Groq", "The fastest to answer. Free to start.", "Recommended"], ["gemini", "Google Gemini", "Uses your Google account. Free to start."], ["ollama", "Ollama", "Free and private, but a large download."], ["other", "Another provider", "For people who already have one."]]
                    ChoiceCard { required property var modelData; width: four.share; height: four.tallest; title: modelData[1]; note: modelData[2]; tag: modelData[3] ?? ""; chosen: Prefs.v.provider === modelData[0]; onPicked: Prefs.set("provider", modelData[0]) }
                }
            }
            KeyCard {
                width: parent.width; steps: true
                which: Prefs.v.provider
                title: ({ groq: "Your Groq key", gemini: "Your Gemini key", ollama: "Ollama on this computer", other: "Your provider" })[which]
                note: which === "ollama" ? "Dash checks that it is running." : which === "other" ? "Its address, and a key if it needs one." : "A key is a password that lets Dash use your account."
                id: card
                onTroubled: choose.reveal(card)
                onPassed: { root.lead(); choose.glideTo(0); Window.window.say(which === "ollama" ? "Ollama is running" : "The key works and is saved", "check") }
            }
            Txt { visible: !Accounts.ready; width: parent.width; kind: "small"; text: Prefs.v.provider === "ollama" ? "Not there yet? Choose Do this later. Dash opens, but it cannot answer until Ollama runs." : "No key yet? Choose Do this later. Dash opens, but it cannot answer until you add one." }
            Row { visible: Prefs.v.provider !== "ollama"; spacing: 9; Icon { name: "lock"; size: 15; color: Theme.c.faint; anchors.verticalCenter: parent.verticalCenter } Txt { kind: "small"; text: "Kept in " + Desk.key_store + " and sent only to that provider."; anchors.verticalCenter: parent.verticalCenter } }
        }
    }
    Component {
        id: sound
        Scroll {
            side: 40; lead: root.short_ ? 32 : 46; most: 600
            Component.onCompleted: Desk.look_again()
            Head { title: "What should Dash listen to?"; note: "Speech becomes text on this computer. The sound itself is never saved or sent." }
            Item { width: 1; height: 2 }
            SoundPicker { width: parent.width; big: true }
        }
    }
    Component {
        id: you
        Scroll {
            side: 40; lead: root.short_ ? 32 : 46; most: 600
            Head { title: "Help Dash sound like you"; note: "Add your résumé or notes and answers use your own experience. You can skip this." }
            Item { width: 1; height: 2 }
            DocumentDrop { width: parent.width; height: 146 }
            FileNotes { width: parent.width }
            Flow {
                width: parent.width; spacing: 8; visible: Docs.items.length > 0
                Repeater { model: Docs.items; Rectangle { required property var modelData; width: Math.min(name.implicitWidth, 240) + 70; height: 34; radius: 10; color: Theme.c.tint; Icon { x: 11; name: "check"; size: 15; color: Theme.c.brand; anchors.verticalCenter: parent.verticalCenter } Txt { id: name; x: 34; width: Math.min(implicitWidth, 240); elide: Text.ElideMiddle; text: modelData.name; kind: "label"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter } IconPush { anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter } size: 28; iconSize: 13; icon: "x"; hint: "Remove"; onClicked: Docs.remove(modelData.id) } } }
            }
            AboutYou { width: parent.width }
        }
    }
    Component {
        id: controls
        Scroll {
            side: 40; lead: root.short_ ? 32 : 46; most: 600
            Head { title: "Where answers appear"; note: "In a small answer window at the edge of your screen. It sits above other apps and never takes the keyboard from you." }
            WindowPicture { width: parent.width; height: root.short_ ? 124 : 158 }
            Item { width: 1; height: 2 }
            Permissions { width: parent.width; visible: needed }
            Group {
                title: "Three shortcuts to know"; icon: "keyboard"; note: "They work in any app. Click one to change it."
                SettingRow { title: "Start or stop listening"; ChordField { name: "listen"; title: "Start or stop listening" } }
                SettingRow { title: "Ask about the selected text"; ChordField { name: "text"; title: "Ask about the selected text" } }
                SettingRow { last: true; title: "Show or hide the answer window"; ChordField { name: "hide"; title: "Show or hide the answer window" } }
            }
            Item { width: 1; height: 2 }
            CaptureChoice { width: parent.width }
        }
    }
    Component {
        id: trying
        Scroll {
            id: page
            side: 40; lead: root.short_ ? 32 : 46; most: 600
            readonly property var turn: Live.turn
            readonly property bool done: turn?.status === "done"
            readonly property string unread: Docs.waiting.length ? (Docs.waiting.length === 1 ? Docs.waiting[0] : Docs.waiting.length + " files") : Docs.busy
            Head { title: page.done ? "That's it. Dash works." : "Try one question"; note: page.done ? "The same answer is in the answer window, at the edge of your screen." : "Press one and watch the answer arrive. The answer window shows it too." }
            Item { width: 1; height: 2 }
            Notice { width: parent.width; warm: true; problem: Accounts.ready ? null : { title: "Nobody can answer yet", fix: "Go back to choose who answers, or open Dash and do it later.", kind: "no_key" }; action: "Choose"; onActed: root.go(1) }
            Column {
                width: parent.width; spacing: 9
                Repeater {
                    model: ["Why do we have leap years?", "Tell me about yourself."]
                    ChoiceCard { required property string modelData; width: parent.width; height: 52; title: modelData; runs: true; enabled: Accounts.ready && !["thinking", "writing"].includes(page.turn?.status); chosen: page.turn?.question === modelData; onPicked: Live.ask(modelData) }
                }
            }
            Item { visible: !!page.turn; width: 1; height: 4 }
            Exchange { visible: !!page.turn; width: parent.width; turn: page.turn; pieces: Live.pieces; tools: false; onAbout: root.go(3) }
            Rectangle {
                // Where the answer will be, so the page does not end in nothing.
                visible: !page.turn && Accounts.ready
                width: parent.width; height: root.short_ ? 118 : 158; radius: 20
                color: Theme.c.panel; border { width: 1; color: Theme.c.line }
                Column {
                    anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 24 }
                    spacing: 12
                    Row { spacing: 10; Orb { mode: "rest"; side: 22; ink: Theme.c.brand } Txt { text: "Your first answer arrives here"; kind: "strong"; anchors.verticalCenter: parent.verticalCenter } }
                    Repeater { model: root.short_ ? [0.92, 0.6] : [0.92, 0.84, 0.5]; Rectangle { required property real modelData; width: (parent?.width ?? 0) * modelData; height: 9; radius: 4.5; color: Theme.c.sunk } }
                }
            }
            Notice { width: parent.width; warm: true; problem: page.done && page.unread ? { title: "This answer does not use your documents yet", fix: Models.ready ? "Dash is still reading " + page.unread + "." : "Dash reads " + page.unread + " when the download ends.", kind: "wait" } : null }
        }
    }
}
