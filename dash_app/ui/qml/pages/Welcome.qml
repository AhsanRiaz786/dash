import QtQuick
import QtQuick.Dialogs
import Dash

// The first run, one thing at a time. It remembers the step, so it can be left and picked up.
Item {
    id: root
    readonly property var steps: ["Hello", "Answers", "Sound", "About you", "Controls", "Try it"].concat(Desk.can_report ? ["Help out"] : [])
    property bool answered: Prefs.v.help_asked   // about the crash reports
    property int step: Math.min(Prefs.v.app_welcome_step, steps.length - 1)
    property bool imported: false
    readonly property bool slim: width < 940
    function go(to) { Prefs.set("app.welcome_step", to); step = to }
    function finish() {
        // People who bring settings from an earlier Dash see what changed. New people don't.
        if (!imported) Prefs.set("app.seen_edition", Desk.edition)
        Window.window.page = "session"
        Prefs.set("app.welcome_step", 0)
        Prefs.set("app.welcomed", true)  // closes this page, so it comes last
    }
    readonly property bool passed: step === 1 ? Accounts.ready : step === 6 ? answered : true
    Component.onCompleted: { if (step > 0) Models.carry_on(); lead() }
    readonly property bool short_: height < 680
    readonly property bool roomy: width > 1240 && height > 820
    readonly property int size: Math.round(Models.megabytes)
    onStepChanged: { if (step === 1 && !Models.ready && !Models.busy) Models.start(); Sound.stop(); Window.window.hush(); lead() }
    Component.onDestruction: if (Window.window) Window.window.inset = 0
    // Enter goes on, without a frame around the button for people who use the mouse.
    readonly property string spot: ["hello", "answers", "sound", "about you", "controls", "try it", "help out"][step]
    function lead() { Window.window.lastPress = Date.now(); forward.forceActiveFocus() }
    Binding { target: root.Window.window; property: "inset"; value: aside.width }

    Rectangle {
        id: aside
        width: root.slim ? 200 : Theme.c.bold ? Math.round(Math.min(root.width * 0.382, root.width - 680)) : 300; height: parent.height
        color: Theme.c.stage
        Item {
            // The sun stands in the corner.
            anchors.fill: parent; clip: true; visible: Theme.c.bold || guide.visible && !root.slim
            Sun {
                width: Theme.c.bold ? aside.width * 1.72 : 330; color: Theme.c.bold ? Theme.c.moon : Qt.tint(Theme.c.stage, Qt.alpha(Theme.c.warm, 0.13))
                x: Theme.c.bold ? -width / 2 : (aside.width - width) / 2; y: Theme.c.bold ? aside.height - height / 2 : guide.y + guide.height * 0.62
            }
        }
        Repeater {
            // The soft theme ends in down here too, the festive one hangs up its ball.
            model: Theme.c.plump ? Math.ceil(aside.height / 30) + 1 : 0
            Rectangle { required property int index; width: 34; height: 34; radius: 17; x: aside.width - 25; y: index * 30 - 17; color: aside.color; antialiasing: true }
        }
        Bauble { id: gold; anchors { right: parent.right; rightMargin: root.slim ? 16 : 44 } size: 20; reach: 34; Connections { target: root; function onStepChanged() { gold.swing(11) } } }
        Row { x: 26; y: 26; spacing: Theme.c.bold ? 14 : 10; Mark { size: 40; seat: Theme.c.bold } Txt { text: "Dash"; kind: "title"; font.pixelSize: 24; color: Theme.c.stageInk; anchors.verticalCenter: parent.verticalCenter } }
        Item {
            x: 30; y: 112; width: parent.width - 60; height: root.steps.length * 40
            Rectangle {
                // One dash slides down as you go.
                x: 0; y: root.step * 40 + 10; width: 3; height: 20; radius: 1.5; color: Theme.c.stageMark
                Behavior on y { enabled: Theme.motion; Spring {} }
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
                    FocusRing { target: stop; radius: 9; pal: Theme.c.bold ? Theme.c : Theme.night }
                    Txt { x: 17; anchors.verticalCenter: parent.verticalCenter; Accessible.ignored: true; text: stop.modelData; kind: "strong"; font.weight: Font.Medium; color: stop.index === root.step ? Theme.c.stageInk : stop.done ? Theme.c.stageSoft : Theme.c.stageDim; Behavior on color { ColorAnimation { duration: Theme.ms(220) } } }
                    readonly property bool later: done && (index === 1 && !Accounts.ready || index === 2 && !Sound.heard || index === 3 && Docs.items.length + Docs.waiting.length === 0 && !Prefs.v.profile_about)
                    Txt { visible: stop.later; anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } Accessible.ignored: true; text: "Later"; kind: "label"; color: Theme.c.stageDim; wrapMode: Text.NoWrap }
                    Tick { on: stop.done && !stop.later; anchors { right: parent.right; rightMargin: 2; verticalCenter: parent.verticalCenter } size: 19; color: Theme.c.stageMark; ink: Theme.c.stage }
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
            visible: room > 84 && root.step !== 6; looks: false; rim: Theme.c.bold && Theme.c.moon.hslLightness < 0.5
            size: Math.min(root.slim ? 132 : Math.max(176, Math.min(aside.width * 0.48, 280)), room)
            x: Theme.c.bold ? parent.width * (root.slim ? 0.46 : 0.36) - width / 2 : (parent.width - width) / 2 - size * 0.05
            y: Theme.c.bold ? files.y - height - 12 : 356 + (room - size) / 2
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
            Txt { width: parent.width; kind: "label"; color: Theme.c.stageSoft; text: Models.ready ? "Speech files are ready" : Models.busy ? "Getting speech files" : Models.paused && !Models.problem ? "Download paused" : "Speech files stopped" }
            Progress { visible: !Models.ready; width: parent.width; value: Models.progress; ink: Theme.c.stageMark; track: Theme.c.stageLine }
            Txt { visible: !Models.ready; width: parent.width; kind: "small"; color: Theme.c.stageSoft; font.features: { "tnum": 1 } text: Models.busy ? Models.detail + ". You can carry on here." : Models.problem?.title ?? Models.detail }
            Push { visible: !Models.ready && !Models.busy; small: true; pal: Theme.c.bold ? Theme.c : Theme.night; text: Models.paused ? "Carry on" : "Download"; icon: "download"; onClicked: Models.start() }
            Row { visible: Models.busy; x: -6; spacing: 2; IconPush { pal: Theme.c.bold ? Theme.c : Theme.night; ink: Theme.c.stageSoft; size: 32; iconSize: 15; icon: "pause"; hint: "Pause the download"; onClicked: Models.pause() } IconPush { pal: Theme.c.bold ? Theme.c : Theme.night; ink: Theme.c.stageSoft; size: 32; iconSize: 15; icon: "x"; hint: "Cancel the download"; onClicked: Models.cancel() } }
        }
    }
    Rectangle {
        // The small circle travels along the split with the steps.
        z: 6; visible: Theme.c.bold
        x: aside.width - width / 2; y: 112 + root.step * 40 + 20 - height / 2
        width: 26; height: 26; radius: 13; color: Theme.c.dot
        Behavior on y { enabled: Theme.motion; Spring {} }
    }
    Item {
        id: right
        anchors { left: aside.right; right: parent.right; top: parent.top; bottom: foot.top }
        Swap {
            anchors.fill: parent; across: true
            show: ({ page: [hello, answers, sound, you, controls, trying, helping][root.step], at: root.step })
        }
    }
    Item {
        id: foot
        anchors { left: aside.right; right: parent.right; bottom: parent.bottom }
        height: 78
        readonly property real edge: Math.max(40, (width - 600) / 2)      // the same edge as the words above
        Rectangle { width: parent.width; height: 1; color: Theme.c.line }
        Row {
            x: foot.edge - 17; anchors.verticalCenter: parent.verticalCenter; spacing: 4
            Push { visible: root.step > 0; text: "Back"; kind: "ghost"; icon: "chevron-left"; onClicked: root.go(root.step - 1) }
            Push { text: "Report a problem"; kind: "ghost"; icon: "bug"; onClicked: Window.window.feedback("problem") }
        }
        Row {
            anchors { right: parent.right; rightMargin: foot.edge; verticalCenter: parent.verticalCenter }
            spacing: 9
            Push { visible: (root.step === 1 && !root.passed) || root.step === 3 && Docs.items.length + Docs.waiting.length === 0 && !Docs.busy; text: root.step === 1 ? "Do this later" : "Add them later"; kind: "ghost"; onClicked: root.go(root.step + 1) }
            Push {
                id: forward
                kind: "main"; next: true
                text: root.step === 0 ? "Set up Dash" : root.step === root.steps.length - 1 ? "Open Dash" : "Continue"
                enabled: root.passed; visible: root.step !== 6 || root.passed
                onClicked: root.step === root.steps.length - 1 ? root.finish() : root.go(root.step + 1)
            }
        }
    }

    component Head: Column {
        property alias title: one.text
        property alias note: two.text
        property bool big: false
        width: parent.width; spacing: 6
        Txt { id: one; width: parent.width; kind: "display"; font.pixelSize: parent.big ? 38 : 31 }
        Txt { id: two; width: parent.width; color: Theme.c.soft; font.pixelSize: parent.big ? 16 : 15 }
    }

    Component {
        id: hello
        Scroll {
            side: 40; lead: root.short_ ? 28 : Math.max(46, (height - 540) * 0.42); most: 600; spacing: root.short_ ? 12 : root.height < 800 ? 16 : root.roomy ? 24 : 20
            FileDialog { id: env; title: "Choose your old settings file"; nameFilters: ["Settings (.env *.env *.txt)", "Everything (*)"]; onAccepted: { const f = Accounts.preview_env(selectedFile); if (f.ok && f.keys + f.settings > 0) { const all = Accounts.apply_env(); root.imported = true; Window.window.say(f.left_out.length ? "Your settings are in, but not the server " + f.left_out[0] + ". Add it yourself if you know it." : all ? "Brought in " + (f.keys + f.settings) + " settings" : "Your settings are in, but not your keys. Add them in the next step.", all && !f.left_out.length ? "check" : "triangle-alert") } else Window.window.say("Dash found nothing to use in that file", "triangle-alert") } }
            Head { big: root.roomy; title: "Say it better, with a little help"; note: "Dash hears the question and finds the answer in your notes." }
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
                            width: use.width; height: root.short_ ? 44 : root.roomy ? 64 : 56
                            Chip { id: chip; name: use.modelData[0]; anchors.verticalCenter: parent.verticalCenter; width: 34; height: 34; radius: 10 }
                            Column { anchors { left: chip.right; leftMargin: 14; right: parent.right; verticalCenter: parent.verticalCenter } Txt { text: use.modelData[1]; kind: "strong" } Txt { width: parent.width; text: use.modelData[2]; kind: "small" } }
                        }
                    }
                }
            }
            Notice { width: parent.width; warm: true; problem: ({ title: "Ask before you use it live", fix: "Many interviews and exams do not allow help, and some places require everyone's consent to be listened to. Follow their rules and the law.", kind: "info" }) }
            Txt { width: parent.width; kind: "small"; text: Models.ready ? "Dash understands English only for now." : "Next, Dash downloads its speech files once: " + root.size + " MB. It understands English only for now." }
            Push { x: -12; small: true; kind: "ghost"; text: root.imported ? "Settings brought in" : "I used Dash before: bring my settings"; icon: root.imported ? "check" : "folder"; enabled: !root.imported; onClicked: env.open() }
        }
    }
    Component {
        id: answers
        Scroll {
            id: choose
            side: 40; lead: root.short_ ? 28 : 46; most: 600; spacing: root.short_ ? 11 : 16
            Head { title: "Who should answer?"; note: "It gets your question and fitting notes, never sound." }
            Item { width: 1; height: 2 }
            Cards {
                id: four
                width: parent.width; columns: 2
                Repeater {
                    model: [["groq", "Groq", "Fast and free. No bank card.", "Recommended"], ["gemini", "Google Gemini", "Free with a Google account."], ["ollama", "Ollama", "AI on your own computer. Free."], ["other", "Another provider", "If you already have one."]]
                    ChoiceCard { required property var modelData; width: four.share; height: four.tallest; maker: modelData[0] === "other" ? "" : modelData[0]; icon: "plug"; title: modelData[1]; note: modelData[2]; tag: modelData[3] ?? ""; chosen: Prefs.v.provider === modelData[0]; onPicked: Prefs.set("provider", modelData[0]) }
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
            side: 40; lead: root.short_ ? 28 : 46; most: 600
            Component.onCompleted: Desk.look_again()
            Head { title: "What should Dash listen to?"; note: "The sound is never saved or sent." }
            Item { width: 1; height: 2 }
            SoundPicker { width: parent.width; big: true }
        }
    }
    Component {
        id: you
        Scroll {
            side: 40; lead: root.short_ ? 28 : 46; most: 600
            Head { title: "Help Dash sound like you"; note: "Add your notes or résumé, or skip this." }
            Item { width: 1; height: 2 }
            DocumentDrop { width: parent.width; height: 146; loud: false }
            FileNotes { width: parent.width }
            Flow {
                width: parent.width; spacing: 8; visible: Docs.items.length > 0
                Repeater { model: Docs.items; Rectangle { required property var modelData; width: Math.min(name.implicitWidth, 240) + 70; height: 34; radius: 10; color: Theme.c.tint; Tick { x: 9; size: 18; anchors.verticalCenter: parent.verticalCenter; Component.onCompleted: celebrate() } Txt { id: name; x: 34; width: Math.min(implicitWidth, 240); elide: Text.ElideMiddle; text: modelData.name; kind: "label"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter } IconPush { anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter } size: 28; iconSize: 13; icon: "x"; hint: "Remove"; onClicked: Docs.remove(modelData.id) } } }
            }
            AboutYou { width: parent.width }
        }
    }
    Component {
        id: controls
        Scroll {
            side: 40; lead: root.short_ ? 28 : 46; most: 600
            Head { title: "Where answers appear"; note: "In a small window above your other apps." }
            WindowPicture { width: parent.width; height: root.height < 800 ? 124 : 158 }
            Item { width: 1; height: 2 }
            Permissions { width: parent.width; visible: needed }
            Group {
                title: "Three shortcuts to know"; icon: "keyboard"; note: "Click one to change it."
                SettingRow { title: "Start or stop listening"; ChordField { name: "listen"; title: "Start or stop listening" } }
                SettingRow { title: "Ask about the selected text"; ChordField { name: "text"; title: "Ask about the selected text" } }
                SettingRow { last: true; title: "Show or hide the answer window"; ChordField { name: "hide"; title: "Show or hide the answer window" } }
            }
            Item { width: 1; height: 2 }
            CaptureChoice { width: parent.width }
        }
    }
    Component { id: helping; HelpOut { onSettled: { root.answered = true; root.lead() } } }
    Component {
        id: trying
        Scroll {
            id: page
            side: 40; lead: root.short_ ? 28 : 46; most: 600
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
            Pane {
                // Where the answer will be, so the page does not end in nothing.
                visible: !page.turn && Accounts.ready
                width: parent.width; height: root.short_ ? 124 : 164
                Column {
                    anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 24 }
                    spacing: 12
                    Row { spacing: 10; Puff { size: 32; looks: false } Txt { text: "Your first answer arrives here"; kind: "strong"; anchors.verticalCenter: parent.verticalCenter } }
                    Repeater { model: root.short_ ? [0.92, 0.6] : [0.92, 0.84, 0.5]; Rectangle { required property real modelData; width: (parent?.width ?? 0) * modelData; height: 9; radius: 4.5; color: Theme.c.sunk } }
                }
            }
            Notice { width: parent.width; warm: true; problem: page.done && page.unread ? { title: "This answer does not use your documents yet", fix: Models.ready ? "Dash is still reading " + page.unread + "." : "Dash reads " + page.unread + " when the download ends.", kind: "wait" } : null }
        }
    }
}
