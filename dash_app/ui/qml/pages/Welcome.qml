import QtQuick
import QtQuick.Dialogs
import Dash

// The first start: Dash asks one thing at a time, and everything can be left for later.
// It remembers the step, so it can be left and picked up.
Item {
    id: root
    readonly property var steps: ["Hello", "Look", "Uses", "You", "Answers", "Sound", "Controls", "Try it"].concat(Desk.can_report ? ["Help out"] : [])
    property bool answered: Prefs.v.help_asked   // about the crash reports
    property int step: Math.min(Prefs.v.app_welcome_step, steps.length - 1)
    readonly property string at: steps[step]
    readonly property string who: Prefs.v.notes_name.split(",")[0].trim()
    readonly property var uses: Prefs.v.profile_uses ? Prefs.v.profile_uses.split(",") : []
    property bool imported: false
    readonly property bool short_: height < 680
    readonly property bool wide: width >= 980          // room for the chat beside the step
    readonly property bool alone: at === "Help out"    // this step brings its own Dash
    readonly property real beside: wide && !alone ? Math.round(Math.min(420, width * 0.37)) + 14 : 0
    // The conversation: what Dash asks at every step, and what the person answered.
    readonly property bool tried: at === "Try it" && Live.turn?.status === "done"
    readonly property var talk: [
        { ask: "Hi, I'm Dash. What should I call you?", more: "So I can greet you, and know which tasks in a meeting are yours.", mine: who ? "I'm " + who + "." : "" },
        { ask: who ? "Nice to meet you, " + who + "! Pick my look." : "Pick my look.", more: "You can change it any time.", mine: ({ light: "Light", dark: "Dark", system: "Same as my device", signature: "Ember", cute: "Peach Fuzz", festive: "Fairy Lights", glass: "Liquid Glass" })[Prefs.v.app_theme] + "." },
        { ask: "What can I help you with?", more: "Choose as many as you like.", mine: list(uses.map(use => names[use] ?? use)) },
        { ask: "Tell me a little about you.", more: "Then my answers sound like yours.", mine: about },
        { ask: "Who should answer?", more: "It gets your question and fitting notes, never sound.", mine: Accounts.ready ? Words.brief[Prefs.v.provider] + "." : "" },
        { ask: "What should I listen to?", more: "I never save the sound, and I never send it.", mine: Prefs.v.audio_source === "system" ? "The computer's sound." : "My microphone." },
        { ask: "This is where my answers appear.", more: "In a small window above your other apps.", mine: "Got it." },
        tried ? { ask: "That's it. I work!", more: "The same answer is in the answer window, at the edge of your screen." }
            : { ask: "Now try one question.", more: Accounts.ready ? "Press one and watch the answer arrive." : "I can't answer yet. First choose who answers, or do it later." }]
    readonly property var names: ({ interviews: "Interviews", meetings: "Meetings", classes: "Classes", calls: "Customer calls", speaking: "Speaking", questions: "Any question" })
    readonly property string about: { const said = Prefs.v.profile_about.trim(), files = Docs.items.length + Docs.waiting.length; return said ? (said.length > 70 ? said.slice(0, 68).trim() + "…" : said) : files ? (files === 1 ? "I gave you a document." : "I gave you " + files + " documents.") : "" }
    function list(all) { return all.length < 2 ? all.map(one => one + ".").join("") : all[0] + all.slice(1, -1).map(one => ", " + one.toLowerCase()).join("") + " and " + all[all.length - 1].toLowerCase() + "." }
    readonly property int size: Math.round(Models.megabytes)
    function go(to) { Prefs.set("app.welcome_step", to); step = to }
    function on() { if (step === steps.length - 1) finish(); else go(step + 1) }
    function finish() {
        // People who bring settings from an earlier Dash see what changed. New people don't.
        if (!imported) Prefs.set("app.seen_edition", Desk.edition)
        Window.window.page = "session"
        Prefs.set("app.welcome_step", 0)
        Prefs.set("app.welcomed", true)  // closes this page, so it comes last
    }
    // Something was said here. Without it the button says Skip, and goes on all the same.
    readonly property bool filled: ({ "Hello": who !== "", "Uses": uses.length > 0, "You": Prefs.v.profile_about !== "" || Prefs.v.profile_goal !== "" || Docs.items.length + Docs.waiting.length > 0, "Answers": Accounts.ready, "Help out": answered })[at] ?? true
    Component.onCompleted: { if (step > 0) Models.carry_on(); lead() }
    onStepChanged: { if (step === 1 && !Models.ready && !Models.busy) Models.start(); Sound.stop(); Window.window.hush(); lead() }
    readonly property string spot: at.toLowerCase()      // what a report of a problem says about the place
    // Enter goes on, without a frame around the button for people who use the mouse.
    function lead() { Window.window.lastPress = Date.now(); forward.forceActiveFocus() }

    Row {
        // Where you are. What is behind you can be opened again.
        id: line
        x: root.beside + (root.width - root.beside - width) / 2; y: 20; spacing: 0
        Repeater {
            model: root.steps
            Item {
                id: stop
                required property string modelData
                required property int index
                readonly property bool here: index === root.step
                readonly property bool done: index < root.step
                width: dash.width + 6; height: 34
                activeFocusOnTab: done
                Accessible.role: Accessible.Button
                Accessible.name: "Step " + (index + 1) + ", " + modelData + (done ? ", done" : here ? ", current" : "")
                Accessible.onPressAction: if (done) root.go(index)
                Keys.onReturnPressed: if (done) root.go(index)
                FocusRing { target: stop; radius: 9 }
                Rectangle {
                    id: dash
                    anchors.centerIn: parent
                    width: stop.here ? 40 : 18; height: over.containsMouse && stop.done ? 7 : 5; radius: height / 2
                    color: stop.here ? Theme.c.brand : stop.done ? Theme.c.warm : Theme.c.line
                    Behavior on width { enabled: Theme.motion; Spring { epsilon: 0.2 } }
                    Behavior on height { NumberAnimation { duration: Theme.ms(140) } }
                    Behavior on color { ColorAnimation { duration: Theme.ms(260) } }
                }
                MouseArea { id: over; anchors.fill: parent; enabled: stop.done; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.go(stop.index) }
                Hint { text: stop.modelData; shown: over.containsMouse }
            }
        }
    }
    Row {
        // The one download goes on in the corner meanwhile.
        id: files
        anchors { right: parent.right; rightMargin: 18 } y: 19; height: 36; spacing: 2
        opacity: root.step > 0 && !Models.ready ? 1 : 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
        Column {
            anchors.verticalCenter: parent.verticalCenter; width: 128; spacing: 6; rightPadding: 6
            Txt { width: 122; horizontalAlignment: Text.AlignRight; kind: "small"; font.features: { "tnum": 1 } wrapMode: Text.NoWrap; elide: Text.ElideRight; text: Models.busy ? Models.detail : Models.problem?.title ?? (Models.paused ? "Paused" : "Speech files") }
            Progress { width: 122; value: Models.progress }
        }
        IconPush { size: 34; iconSize: 15; anchors.verticalCenter: parent.verticalCenter; icon: Models.busy ? "pause" : "download"; hint: Models.busy ? "Pause the speech files" : "Get the speech files"; onClicked: if (Models.busy) Models.pause(); else Models.start() }
    }
    Bauble { id: gold; x: root.beside ? 40 : 30; z: 1; size: 16; reach: 30; Connections { target: root; function onStepChanged() { gold.swing(11) } } }

    Guide {
        // Dash asks the questions itself, and answers what happens.
        id: guide
        readonly property bool waiting: ["thinking", "writing"].includes(Live.turn?.status)
        visible: opacity > 0; opacity: root.alone ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
        wide: root.wide; tight: root.short_
        x: wide ? 14 : foot.edge; y: wide ? 14 : 60
        width: wide ? root.beside - 14 : root.width - foot.edge * 2
        height: wide ? root.height - 28 : Math.max(root.short_ ? 92 : 116, tall)
        talk: root.talk; at: Math.min(root.step, root.talk.length - 1); looks: root.at === "Hello"; level: Sound.level
        mood: ({ "Answers": Accounts.testing ? "thinking" : "idle", "Sound": Sound.on ? "listening" : "idle", "You": Docs.busy ? "thinking" : "idle",
            "Try it": waiting ? "thinking" : "idle" })[root.at] || "idle"
        onBack: step => root.go(step)
        readonly property var cheers: ({ interviews: "Interviews? We can practise them too.", meetings: "I'll write down who does what.", classes: "I'll explain what goes by too fast.", calls: "I'll keep the good answers ready.", speaking: "I'll count your ums. Kindly.", questions: "Ask me anything, any time." })
        property var chosen: root.uses
        onChosenChanged: { const fresh = root.uses.find(use => !had.includes(use)); if (root.at === "Uses" && fresh) react("success", cheers[fresh]); had = root.uses }
        property var had: root.uses.slice()
        readonly property string company: Prefs.v.provider
        onCompanyChanged: if (root.at === "Answers") reply = ({ groq: "It's free, and you need no bank card.", gemini: "It's free with a Google account.", ollama: "Then your questions stay on this computer.", other: "Tell me where to find it." })[company] ?? "You pay them for what you use."
        readonly property string dress: Prefs.v.app_theme
        onDressChanged: if (root.at === "Look") react("success", dress === "dark" ? "Easy on the eyes." : dress === "glass" ? "Ooh, shiny." : "Looks good on me!")
        Connections { target: Accounts; function onTested(name, ok, detail) { if (root.at === "Answers") guide.react(ok ? "success" : "worried", ok ? "It works! I can answer now." : "That didn't work yet. The reason is beside it.") } }
        Connections { target: Sound; property bool was: false; function onChanged() { if (Sound.heard && !was) guide.react("success", "I can hear it!"); was = Sound.heard } }
        Connections { target: Docs; property int was: Docs.items.length; function onChanged() { if (Docs.items.length > was) guide.react("success", "Got it. I'll use it in my answers."); was = Docs.items.length } }
        Connections { target: Live; enabled: root.at === "Try it"; function onAnswered() { guide.react(Live.turn?.status === "done" ? "success" : "worried", Live.turn?.status === "done" ? "" : "That didn't work. The reason is under the question.") } }
    }
    Item {
        x: root.beside; width: parent.width - root.beside
        anchors { top: parent.top; bottom: foot.top; topMargin: root.alone || root.wide ? 60 : guide.y + guide.height + 4 }
        Swap {
            anchors.fill: parent; across: true
            show: ({ page: [hello, look, wishes, you, answers, sound, controls, trying, helping][root.step], at: root.step })
        }
    }
    Item {
        id: foot
        x: root.beside; width: parent.width - x; anchors.bottom: parent.bottom
        height: 82
        readonly property real edge: Math.max(24, (width - 600) / 2)      // the same edge as the words above
        Row {
            x: foot.edge - 14; anchors.verticalCenter: parent.verticalCenter; spacing: 4; add: PopIn {}
            move: MakeRoom {}
            Push { visible: root.step > 0; text: "Back"; kind: "ghost"; icon: "chevron-left"; onClicked: root.go(root.step - 1) }
            Push { visible: root.step === 0; text: root.imported ? "Settings brought in" : "I used Dash before"; kind: "ghost"; icon: root.imported ? "check" : "folder"; enabled: !root.imported; onClicked: env.open() }
        }
        IconPush { anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter } visible: foot.edge > 80; icon: "bug"; hint: "Report a problem"; above: true; onClicked: Window.window.feedback("problem") }
        Push {
            id: forward
            anchors { right: parent.right; rightMargin: foot.edge; verticalCenter: parent.verticalCenter }
            next: true; kind: root.filled ? "main" : "plain"
            text: root.step === root.steps.length - 1 ? "Open Dash" : root.filled ? "Continue" : root.at === "Answers" ? "Later" : "Skip"
            visible: root.at !== "Help out" || root.filled
            onClicked: root.on()
        }
    }
    FileDialog { id: env; title: "Choose your old settings file"; nameFilters: ["Settings (.env *.env *.txt)", "Everything (*)"]; onAccepted: { const f = Accounts.preview_env(selectedFile); if (f.ok && f.keys + f.settings > 0) { const all = Accounts.apply_env(); root.imported = true; Window.window.say(f.left_out.length ? "Your settings are in, but not the server " + f.left_out[0] + ". Add it yourself if you know it." : all ? "Brought in " + (f.keys + f.settings) + " settings" : "Your settings are in, but not your keys. Add them in the next step.", all && !f.left_out.length ? "check" : "triangle-alert") } else Window.window.say("Dash found nothing to use in that file", "triangle-alert") } }

    component Step: Scroll { side: 30; lead: root.short_ ? 12 : 20; most: 600; spacing: root.short_ ? 11 : 16; middle: root.wide }

    Component {
        id: hello
        Step {
            Item {
                width: parent.width; height: 46
                Field {
                    id: called
                    width: 320; anchors.horizontalCenter: parent.horizontalCenter
                    name: "Your name"; placeholder: "Your first name"; text: Prefs.v.notes_name
                    onEdited: Prefs.set("notes.name", text)
                    onAccepted: root.on()
                    Component.onCompleted: Qt.callLater(called.begin)
                    function begin() { if (root.step === 0) root.Window.window?.put(called.input) }
                }
            }
            Txt { visible: !Models.ready; width: parent.width; horizontalAlignment: Text.AlignHCenter; kind: "small"; text: "Next, I download my speech files once: " + root.size + " MB. I understand English only for now." }
        }
    }
    Component {
        id: wishes
        Step {
            Uses { width: parent.width }
            Notice { width: parent.width; warm: true; problem: root.uses.some(one => one !== "speaking" && one !== "questions") ? { title: "Ask before you use it live", fix: "Many interviews and exams do not allow help, and some places require everyone's consent to be listened to. Follow their rules and the law.", kind: "info" } : null }
        }
    }
    Component {
        id: you
        Step {
            readonly property bool prepares: root.uses.length === 0 || root.uses.includes("interviews") || root.uses.includes("speaking")
            Kept {
                id: job
                key: "profile.about"; title: "What do you do?"; least: 64; example: "For example: I lead a team of six in a shop."
                Flow {
                    // A first line with one press. The rest can be typed after it.
                    visible: job.value.trim() === ""; width: parent.width; spacing: 8
                    Repeater {
                        model: ["I'm a student.", "I'm looking for a job.", "I'm a developer.", "I lead a team.", "I work in sales."]
                        Pill { required property string modelData; text: modelData; icon: "plus"; onClicked: { job.fill(modelData + " "); job.keep(); root.Window.window.put(job.input); job.input.cursorPosition = job.input.length } }
                    }
                }
            }
            Kept { visible: prepares; key: "profile.goal"; title: "What are you preparing for?"; least: 64; example: "A job title is enough. A whole job description is better." }
            DocumentDrop { width: parent.width; loud: false; face: false }
            FileNotes { width: parent.width }
        }
    }
    Component {
        id: look
        Step {
            Panel { width: parent.width; pad: 20; ThemePicker { width: parent.width } }
        }
    }
    Component {
        id: answers
        Step {
            id: choose
            readonly property var others: ["openrouter", "deepseek", "opencode", "cohere", "commandcode", "other"]
            readonly property bool rare: others.includes(Prefs.v.provider)
            Item { width: 1; height: 2 }
            Cards {
                id: four
                width: parent.width; columns: 3
                Repeater {
                    model: [["groq", "Groq", "Free, no bank card.", "Best to start"], ["gemini", "Gemini", "Free with Google."], ["openai", "OpenAI", "Pay as you go."], ["claude", "Claude", "Pay as you go."], ["ollama", "Ollama", "On this computer."], ["", "More", "Five others, or yours."]]
                    ChoiceCard { required property var modelData; width: four.share; height: four.tallest; maker: modelData[0]; icon: "plug"; title: modelData[1]; note: modelData[3] ?? modelData[2]; chosen: modelData[0] ? Prefs.v.provider === modelData[0] : choose.rare; onPicked: Prefs.set("provider", modelData[0] || (choose.rare ? Prefs.v.provider : "openrouter")) }
                }
            }
            Flow {
                visible: choose.rare; width: parent.width; spacing: 8
                Repeater { model: choose.others; Pill { required property string modelData; text: Words.brief[modelData]; icon: Prefs.v.provider === modelData ? "check" : "plus"; onClicked: Prefs.set("provider", modelData) } }
            }
            KeyCard {
                width: parent.width; steps: true
                which: Prefs.v.provider
                title: which === "ollama" ? "Ollama on this computer" : which === "other" ? "Your provider" : "Your " + Words.brief[which] + " key"
                note: which === "ollama" ? "Dash checks that it is running." : which === "other" ? "Its address, and a key if it needs one." : "A key is a password that lets Dash use your account."
                id: card
                onTroubled: choose.reveal(card)
                onPassed: { root.lead(); choose.glideTo(0); Window.window.say(which === "ollama" ? "Ollama is running" : "The key works and is saved", "check") }
            }
            Txt { visible: !Accounts.ready; width: parent.width; kind: "small"; text: Prefs.v.provider === "ollama" ? "Not there yet? Press Later. Dash opens, but it cannot answer until Ollama runs." : "No key yet? Press Later. Dash opens, but it cannot answer until you add one." }
            Row { visible: Prefs.v.provider !== "ollama"; spacing: 9; Icon { name: "lock"; size: 15; color: Theme.c.faint; anchors.verticalCenter: parent.verticalCenter } Txt { kind: "small"; text: "Kept in " + Desk.key_store + " and sent only to that provider."; anchors.verticalCenter: parent.verticalCenter } }
        }
    }
    Component {
        id: sound
        Step {
            Component.onCompleted: Desk.look_again()
            Item { width: 1; height: 2 }
            SoundPicker { width: parent.width; big: true }
            Group {
                visible: root.uses.length === 0 || root.uses.some(use => ["meetings", "calls", "classes"].includes(use))
                title: "Your notes"; icon: "list-checks"
                SettingRow { last: true; title: "Write notes of my meetings"; note: "Tasks, decisions and open questions, when you stop."; NotesSwitch {} }
            }
        }
    }
    Component {
        id: controls
        Step {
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
        Step {
            id: page
            readonly property var turn: Live.turn
            readonly property bool done: turn?.status === "done"
            readonly property string unread: Docs.waiting.length ? (Docs.waiting.length === 1 ? Docs.waiting[0] : Docs.waiting.length + " files") : Docs.busy
            Item { width: 1; height: 2 }
            Notice { width: parent.width; warm: true; problem: Accounts.ready ? null : { title: "Nobody can answer yet", fix: "Go back to choose who answers, or open Dash and do it later.", kind: "no_key" }; action: "Choose"; onActed: root.go(root.steps.indexOf("Answers")) }
            Column {
                width: parent.width; spacing: 9
                Repeater {
                    // Something from what they said they want help with.
                    readonly property var some: ({ interviews: "Tell me about yourself.", speaking: "How do I stop saying um?", meetings: "What does return on investment mean?", calls: "How do I answer “That is too expensive”?", classes: "Why do we have leap years?", questions: "Why is the sky blue?" })
                    model: root.uses.concat(["classes", "interviews"]).filter((use, i, all) => all.indexOf(use) === i).slice(0, 2).map(use => some[use])
                    ChoiceCard { required property string modelData; width: parent.width; height: 52; title: modelData; runs: true; enabled: Accounts.ready && !["thinking", "writing"].includes(page.turn?.status); chosen: page.turn?.question === modelData; onPicked: Live.ask(modelData) }
                }
            }
            Item { visible: !!page.turn; width: 1; height: 4 }
            Exchange { visible: !!page.turn; width: parent.width; turn: page.turn; pieces: Live.pieces; tools: false; onAbout: root.go(root.steps.indexOf("You")) }
            Pane {
                // Where the answer will be, so the page does not end in nothing.
                visible: !page.turn && Accounts.ready
                width: parent.width; height: root.short_ ? 124 : 164
                Column {
                    anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 24 }
                    spacing: 12
                    Txt { text: "Your first answer arrives here"; kind: "strong" }
                    Repeater { model: root.short_ ? [0.92, 0.6] : [0.92, 0.84, 0.5]; Rectangle { required property real modelData; width: (parent?.width ?? 0) * modelData; height: 9; radius: 4.5; color: Theme.c.sunk } }
                }
            }
            Notice { width: parent.width; warm: true; problem: page.done && page.unread ? { title: "This answer does not use your documents yet", fix: Models.ready ? "Dash is still reading " + page.unread + "." : "Dash reads " + page.unread + " when the download ends.", kind: "wait" } : null }
        }
    }
}
