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
    Component.onCompleted: { if (step > 0 && !Models.ready) Models.start() }
    onStepChanged: { if (step === 1 && !Models.ready && !Models.busy) Models.start(); Sound.stop() }

    Rectangle {
        id: aside
        width: root.slim ? 200 : 300; height: parent.height
        color: Theme.day.deep
        Mark { x: 30; y: 30; size: 34; ink: "#EFF3F2" }
        Item {
            x: 30; y: 112; width: parent.width - 60; height: root.steps.length * 40
            Rectangle {
                // One dash slides down as you go.
                x: 0; y: root.step * 40 + 10; width: 3; height: 20; radius: 1.5; color: "#FF9A5B"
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
                    Accessible.name: "Step " + (index + 1) + ", " + modelData + (done ? ", done" : index === root.step ? ", current" : "")
                    Keys.onReturnPressed: if (done) root.go(index)
                    FocusRing { target: stop; radius: 9; pal: Theme.night }
                    Txt { x: 17; anchors.verticalCenter: parent.verticalCenter; text: stop.modelData; kind: "strong"; font.weight: Font.Medium; color: stop.index === root.step ? "#EFF3F2" : stop.done ? "#A9C0BF" : "#5F7F82"; Behavior on color { ColorAnimation { duration: Theme.ms(220) } } }
                    Icon { visible: stop.done; anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } name: "check"; size: 15; weight: 2.4; color: "#7FD1C7" }
                    MouseArea { anchors.fill: parent; enabled: stop.done; cursorShape: Qt.PointingHandCursor; onClicked: root.go(stop.index) }
                }
            }
        }
        Column {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 30 }
            spacing: 9
            visible: root.step > 0
            Txt { width: parent.width; kind: "label"; color: "#A9C0BF"; text: Models.ready ? "Speech files are ready" : Models.busy ? "Getting speech files" : "Speech files stopped" }
            Progress { visible: !Models.ready; width: parent.width; value: Models.progress; ink: "#FF9A5B" }
            Txt { visible: !Models.ready; width: parent.width; kind: "small"; color: "#7F9A9B"; font.features: { "tnum": 1 } text: Models.busy ? Models.detail + ". You can carry on." : Models.problem?.title ?? "" }
            Push { visible: !Models.ready && !Models.busy; small: true; pal: Theme.night; text: "Try again"; icon: "refresh-cw"; onClicked: Models.start() }
        }
    }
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
        Push { visible: root.step > 0; x: 40; anchors.verticalCenter: parent.verticalCenter; text: "Back"; kind: "ghost"; icon: "chevron-left"; onClicked: root.go(root.step - 1) }
        Row {
            anchors { right: parent.right; rightMargin: 40; verticalCenter: parent.verticalCenter }
            spacing: 9
            Push { visible: (root.step === 1 && !root.passed) || root.step === 3 && Docs.items.length === 0; text: root.step === 1 ? "Add a key later" : "Add them later"; kind: "ghost"; onClicked: root.go(root.step + 1) }
            Push {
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
            side: 40; lead: 46; most: 600; spacing: 20
            FileDialog { id: env; title: "Choose your old settings file"; nameFilters: ["Settings (.env *.env *.txt)", "Everything (*)"]; onAccepted: { const f = Accounts.preview_env(selectedFile); if (f.ok && f.keys + f.settings > 0) { Accounts.apply_env(); root.imported = true; Window.window.say("Brought in " + (f.keys + f.settings) + " settings", "check") } else Window.window.say("Dash found nothing to use in that file", "triangle-alert") } }
            Item {
                width: parent.width; height: 74
                Voice {
                    id: line
                    width: parent.width; height: 74; bars: 61; thick: 3.6; open: true
                    // Plays once: the dash opens, speaks, and settles.
                    property int beat: 0
                    Timer { interval: 60; repeat: true; running: Theme.motion && line.beat < 58; onTriggered: { line.beat++; line.level = line.beat > 46 ? 0 : 0.42 + 0.5 * Math.abs(Math.sin(line.beat * 0.55) * Math.sin(line.beat * 0.21)); if (line.beat === 57) line.open = false } }
                    Component.onCompleted: if (!Theme.motion) open = false
                }
            }
            Head { title: "Say it better, with a little help"; note: "Dash hears a question, looks in your notes, and shows an answer to put in your own words." }
            Column {
                width: parent.width; spacing: 2
                Repeater {
                    model: [["messages-square", "Practise", "Answer real interview questions and hear what to improve."], ["users", "Meetings and classes", "Keep up when a term or a question catches you out."], ["laptop", "Mock interviews", "Run one with a friend and compare your answers."]]
                    Rise {
                        id: use
                        required property var modelData
                        required property int index
                        width: parent.width; order: 3 + index
                        Item {
                            width: use.width; height: 56
                            Chip { id: chip; name: use.modelData[0]; anchors.verticalCenter: parent.verticalCenter; width: 34; height: 34; radius: 10 }
                            Column { anchors { left: chip.right; leftMargin: 14; right: parent.right; verticalCenter: parent.verticalCenter } Txt { text: use.modelData[1]; kind: "strong" } Txt { width: parent.width; text: use.modelData[2]; kind: "small" } }
                        }
                    }
                }
            }
            Notice { width: parent.width; warm: true; problem: ({ title: "Ask before you use it live", fix: "Many interviews and exams do not allow help, and some places require everyone's consent to be listened to. Follow their rules and the law where you are.", kind: "info" }) }
            Push { small: true; kind: "ghost"; text: root.imported ? "Settings brought in" : "I used Dash before: bring my settings"; icon: root.imported ? "check" : "folder"; enabled: !root.imported; onClicked: env.open() }
        }
    }
    Component {
        id: answers
        Scroll {
            side: 40; lead: 46; most: 600
            Head { title: "Who should answer?"; note: "Dash uses your own account, so you decide what it costs. All three have a free way to start." }
            Item { width: 1; height: 2 }
            Row {
                id: three
                width: parent.width; spacing: 12
                Repeater {
                    model: [["groq", "zap", "Groq", "The fastest to answer."], ["gemini", "eye", "Gemini", "Strong with pictures."], ["ollama", "cpu", "Ollama", "Runs on this computer."]]
                    ChoiceCard { required property var modelData; width: (three.width - 24) / 3; height: 76; icon: ""; title: modelData[2]; note: modelData[3]; tag: ""; chosen: Prefs.v.provider === modelData[0]; onPicked: Prefs.set("provider", modelData[0]) }
                }
            }
            KeyCard {
                width: parent.width
                which: Prefs.v.provider
                title: ({ groq: "Your Groq key", gemini: "Your Gemini key", ollama: "Ollama on this computer" })[which]
                note: which === "ollama" ? "Dash checks that it is running." : "Create one on their site, copy it, and paste it here."
                onPassed: Window.window.say(which === "ollama" ? "Ollama is running" : "The key works and is saved", "check")
            }
            Row { spacing: 9; Icon { name: "lock"; size: 15; color: Theme.c.faint; anchors.verticalCenter: parent.verticalCenter } Txt { kind: "small"; text: "Kept in " + (Desk.mac ? "your Keychain" : "Windows Credential Manager") + " and sent only to that provider."; anchors.verticalCenter: parent.verticalCenter } }
        }
    }
    Component {
        id: sound
        Scroll {
            side: 40; lead: 46; most: 600
            Component.onCompleted: Desk.look_again()
            Head { title: "What should Dash listen to?"; note: "Speech becomes text on this computer. The sound itself is never saved or sent." }
            Item { width: 1; height: 2 }
            SoundPicker { width: parent.width }
        }
    }
    Component {
        id: you
        Scroll {
            side: 40; lead: 46; most: 600
            Head { title: "Help Dash sound like you"; note: "Add your résumé or notes and answers use your own experience. You can skip this." }
            Item { width: 1; height: 2 }
            DocumentDrop { width: parent.width; height: 150 }
            Notice { width: parent.width; problem: Docs.problem; closable: true; warm: Docs.problem?.kind === "wait"; onClosed: Docs.dismiss() }
            Flow {
                width: parent.width; spacing: 8; visible: Docs.items.length > 0
                Repeater { model: Docs.items; Rectangle { required property var modelData; width: Math.min(name.implicitWidth, 240) + 70; height: 34; radius: 10; color: Theme.c.tint; Icon { x: 11; name: "check"; size: 15; weight: 2.4; color: Theme.c.brand; anchors.verticalCenter: parent.verticalCenter } Txt { id: name; x: 34; width: Math.min(implicitWidth, 240); elide: Text.ElideMiddle; text: modelData.name; kind: "label"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter } IconPush { anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter } size: 28; iconSize: 13; icon: "x"; hint: "Remove"; onClicked: Docs.remove(modelData.id) } } }
            }
            AboutYou { width: parent.width }
        }
    }
    Component {
        id: controls
        Scroll {
            side: 40; lead: 46; most: 600
            Head { title: "Three shortcuts to know"; note: "They work in any app. You can change them all later." }
            Item { width: 1; height: 2 }
            Group {
                visible: Desk.mac && !(Desk.permissions.screen && Desk.permissions.accessibility)
                title: "macOS needs your permission"; icon: "lock"
                SettingRow { title: "Screen and system audio"; note: "To hear the computer and read a screenshot you ask about."; Push { small: true; text: Desk.permissions.screen ? "Allowed" : "Allow"; icon: Desk.permissions.screen ? "check" : "external-link"; enabled: !Desk.permissions.screen; onClicked: Desk.ask_permission("screen") } }
                SettingRow { last: true; title: "Accessibility"; note: "For shortcuts and copying the text you select."; Push { small: true; text: Desk.permissions.accessibility ? "Allowed" : "Allow"; icon: Desk.permissions.accessibility ? "check" : "external-link"; enabled: !Desk.permissions.accessibility; onClicked: Desk.ask_permission("accessibility") } }
            }
            Group {
                title: "Shortcuts"; icon: "keyboard"
                SettingRow { title: "Start or stop listening"; ChordField { name: "listen"; title: "Start or stop listening" } }
                SettingRow { title: "Ask about the selected text"; ChordField { name: "text"; title: "Ask about the selected text" } }
                SettingRow { last: true; title: "Show or hide the overlay"; ChordField { name: "hide"; title: "Show or hide the overlay" } }
            }
            Item { width: 1; height: 2 }
            CaptureChoice { width: parent.width }
        }
    }
    Component {
        id: trying
        Scroll {
            id: page
            side: 40; lead: 46; most: 600
            readonly property var turn: Live.turn
            readonly property bool done: turn?.status === "done"
            Head { title: page.done ? "That's it. Dash works." : "Try one question"; note: page.done ? "The same answer is in the overlay, at the edge of your screen." : "Press the question and watch the answer arrive. The overlay shows it too." }
            Item { width: 1; height: 2 }
            Notice { width: parent.width; warm: true; problem: Accounts.ready ? null : { title: "Dash has no key yet", fix: "Add one to see an answer, or open Dash and do it later.", kind: "no_key" }; action: "Add a key"; onActed: root.go(1) }
            Column {
                width: parent.width; spacing: 9
                Repeater {
                    model: ["What is a hash table, and what happens when two keys collide?", "Tell me about yourself."]
                    ChoiceCard { required property string modelData; width: parent.width; height: 52; title: modelData; enabled: Accounts.ready && !["thinking", "writing"].includes(page.turn?.status); chosen: page.turn?.question === modelData; onPicked: Live.ask(modelData) }
                }
            }
            Rectangle {
                visible: !!page.turn
                width: parent.width; height: reply.implicitHeight + 44; radius: 18
                color: Theme.day.deep; border { width: 1; color: Theme.night.line }
                Column {
                    id: reply
                    x: 22; y: 22; width: parent.width - 44; spacing: 12
                    Voice { width: 60; height: 18; bars: 11; thick: 2.6; ink: "#7FD1C7"; busy: page.turn?.status === "thinking" || page.turn?.status === "writing" }
                    Answer { width: parent.width; pieces: Live.pieces; pal: Theme.night }
                    Txt { visible: page.turn?.status === "failed"; width: parent.width; color: "#FFBE94"; text: (page.turn?.problem?.title ?? "") + " " + (page.turn?.problem?.fix ?? "") }
                }
            }
        }
    }
}
