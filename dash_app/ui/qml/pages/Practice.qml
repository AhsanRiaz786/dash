import QtQuick
import Dash

Scroll {
    id: page
    crisp: true
    whole: card
    readonly property bool roomy: height > 640 && width > 700
    // The answer field takes the room that nothing else needs, so a large window is used and a small one does not scroll.
    // Outside an interview it always leaves room for the earlier answers, so it is as tall for every question.
    readonly property real rest: lead * 2 + heads.height + (Coach.mock ? dashes.height : chips.height) + card.height + buttons.height + spacing * 5 + 10
        + (!Coach.mock && roomy ? 72 + spacing : 0) + (trouble.visible ? trouble.height + spacing : 0)
    readonly property int field: Coach.phase === "thinking" ? 60 : Math.round(Math.max(118, Math.min(360, height - rest)))
    // Two ways to begin: the four topics for any job, and more for programmers.
    readonly property var general: Coach.topics.slice(0, 4)
    readonly property var technical: Coach.topics.slice(4)
    property bool deeper: Coach.topic === "" || technical.includes(Coach.topic)
    readonly property bool choosing: asking && !Coach.mock
    readonly property bool working: Coach.phase === "opening" || Coach.phase === "writing" || Coach.phase === "thinking"
    readonly property bool judged: Coach.phase === "feedback" || (Coach.phase === "thinking" && !!Coach.feedback.worked)
    // The bridge keeps the draft, so it survives a look at another page.
    Connections { target: Coach; function onChanged() { if (say.text !== Coach.answer) say.put(Coach.answer) } }
    // First the question makes room. Only what does not fit then moves the page.
    onJudgedChanged: { room.stop(); if (judged) room.start() }
    Timer { id: room; interval: Theme.ms(340) + 20; onTriggered: page.reveal(result) }
    // The keyboard goes where the next thing happens: into the answer for a new question, then to the way on.
    function to_answer() { Qt.callLater(() => { if (say.visible) page.Window.window?.put(say.input) }) }
    readonly property bool heard: Coach.phase === "feedback" && !choosing
    onHeardChanged: if (heard) Qt.callLater(() => { if (onward.visible) page.Window.window?.rest(onward) })
    // No message may cover these.
    readonly property Item ways: judged ? further : buttons
    onWaysChanged: if (visible && Window.window) Window.window.free = ways
    readonly property bool stays: true
    function arrived() { say.put(Coach.answer); Window.window.free = ways; if (Coach.phase === "ready") Qt.callLater(() => page.Window.window?.rest(say.input)) }
    readonly property bool over: Coach.phase === "summary"
    property bool adding: false
    property bool asking: false
    property bool detour: false         // the setup of an interview sent the person to their own questions
    function bring(from) { asking = false; detour = from; adding = true; following = null; glideTo(0); Qt.callLater(() => page.Window.window?.put(own.input)) }
    property bool dealt: false          // the first question of an interview is simply there
    property int size: 5
    property int spent: 0
    function clock(seconds) { return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0") }
    readonly property int given: Coach.mock_answers.filter(one => one.status !== "skipped").length
    readonly property int lost: Coach.mock_answers.filter(one => one.status !== "skipped" && !one.kept).length
    function quit() {
        if (!given) { Coach.leave_mock(); return }
        const window = page.Window.window
        window.ask("Leave this interview?", page.why, "Leave", () => { const all = !page.lost; Coach.leave_mock(); window.say(all ? "Interview ended. Your answers are in History." : "Interview ended", "check") }, "x", "Stay")
    }
    // Everything is in History already, or the person is asked first.
    function leave_results() {
        if (!lost) { Coach.leave_mock(); return }
        page.Window.window.ask("Leave these results?", page.why, "Leave", () => Coach.leave_mock(), "x", "Stay")
    }
    readonly property string why: lost === 0 ? "Your " + (given === 1 ? "answer stays" : given + " answers stay") + " in History, with the feedback that has arrived." :
        !Prefs.v.history_save ? "History is off, so your " + (given === 1 ? "answer and its" : given + " answers and their") + " feedback are gone when you leave." :
        "Dash could not save " + (lost === 1 ? "one of your answers" : lost + " of your answers") + ". What is not in History is gone when you leave."
    Connections { target: Coach; function onLeft() { page.Window.window.say("Your answer is kept with its question", "pencil", "Go back", () => Coach.back(), "draft") } }
    // What went wrong is never left below the edge of a small window.
    function show_trouble() { if (trouble.visible && trouble.mapToItem(page, 0, trouble.height).y > page.height - 20) reveal(trouble) }
    function hand_in() { if (!say.text.trim() || working) return; page.spent = 0; Window.window.hush("draft"); const next = Coach.mock; Coach.submit(say.text); if (next) to_answer() }
    function keep() { gone.head = topic.text; gone.line = ask.text }
    readonly property int asks: judged ? (roomy ? 21 : 18) : Coach.question.text.length > 170 ? (roomy ? 22 : 18) : Coach.question.text.length > 110 ? (roomy ? 26 : 21) : roomy ? 32 : 25      // how large the question is written
    Timer { interval: 1000; repeat: true; running: Coach.mock && !page.over; onRunningChanged: page.spent = Coach.spent(); onTriggered: page.spent = Coach.spent() }
    function parted() {
        if (page.Window.window?.free === ways) page.Window.window.free = null
        if (Coach.phase === "recording") Desk.notice("Recording stopped. What you said is written down in Practice.", "check")
        Coach.finish()
    }

    Item {
        width: parent.width; height: heads.height
        Column {
            id: heads
            width: parent.width - side.width - 20; spacing: 5
            RollText { arrive: true; text: Coach.mock ? "Mock interview" : "Practice"; kind: "display"; font.pixelSize: 30 }
            Txt { width: parent.width; color: Theme.c.soft; text: page.over ? "What worked in each answer, and what to change." : Coach.mock ? "Answer each question. The feedback waits until the end." : "Answer out loud or in writing, and see what to change." }
        }
        Row {
            id: side
            anchors { right: parent.right; top: parent.top; topMargin: 3 }
            spacing: 9; add: PopIn {}
            move: MakeRoom {}
            Push { visible: !Coach.mock; text: "Mock interview"; icon: "users"; onClicked: { page.adding = false; page.asking = !page.asking } }
            Push { visible: Coach.mock && !page.over; text: "Leave"; icon: "x"; kind: "ghost"; onClicked: page.quit() }
            Push { visible: page.over; text: "Back to practice"; next: true; onClicked: page.leave_results() }
        }
    }
    Fold { width: parent.width; open: page.asking && !Coach.mock
    Panel {
        width: parent.width
        Column {
        width: parent.width; spacing: 8
        Item {
            width: parent.width; height: 42
            Column {
                anchors { left: parent.left; right: many.left; rightMargin: 14; verticalCenter: parent.verticalCenter }
                Txt { text: "How many questions?"; kind: "strong" }
                Txt { width: parent.width; text: (Coach.topic === "Yours" ? "From your own questions." : Coach.topic ? "From the topic " + Coach.topic + "." : "A mix of all topics.") + " Pick another topic below."; kind: "small" }
            }
            Segments { id: many; anchors { right: begin.left; rightMargin: 12; verticalCenter: parent.verticalCenter } name: "How many questions"; value: String(page.size); options: ["3", "5", "8"].map(n => ({ id: n, label: n })); onPicked: id => page.size = Number(id) }
            Push { id: begin; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: "Begin"; kind: "main"; next: true; onClicked: { page.dealt = true; Coach.start_mock(page.size); page.asking = false; page.dealt = false; page.to_answer() } }
        }
        Push { x: -12; small: true; kind: "ghost"; icon: "file-text"; text: "Use a job description"; onClicked: page.bring(true) }
        }
    } }
    Flow {
        id: chips
        visible: !Coach.mock
        width: parent.width; spacing: 8; add: PopIn {}
        move: MakeRoom {}
        Repeater {
            model: [...page.general, ...(Coach.own.length ? ["Yours"] : []), ...(page.deeper ? [...page.technical, ""] : [])]
            Pill { required property string modelData; text: modelData === "Yours" ? "Your questions" : modelData || "All topics"; chosen: Coach.topic === modelData; enabled: !page.working; onClicked: Coach.pick(modelData) }
        }
        Pill { visible: !page.deeper; text: "Programming"; icon: "code"; enabled: !page.working; onClicked: page.deeper = true }
        Pill { text: "Add yours"; hint: "Write your own, or make them from a job description"; icon: "plus"; enabled: !page.working; open: page.adding; onClicked: if (page.adding) page.adding = false; else page.bring(false) }
    }
    Fold { width: parent.width; open: page.adding && !Coach.mock; OwnQuestions { id: own; width: parent.width; onAdded: {
        page.adding = false; page.glideTo(0)
        if (Coach.topic !== "Yours") Coach.pick("Yours")
        if (!page.detour) { page.to_answer(); return }
        page.detour = false; page.asking = true      // back to the setup they came from
        Qt.callLater(() => page.Window.window?.put(begin))
    } } }
    Row {
        id: dashes
        // One dash per question. The current one is longer.
        visible: Coach.mock && !page.over
        spacing: 7
        Repeater {
            model: Coach.mock_size
            Rectangle { required property int index; readonly property int now: Coach.mock_answers.length; width: index === now ? 44 : 22; height: 5; radius: 2.5; anchors.verticalCenter: parent.verticalCenter; color: index < now ? Theme.c.brand : index === now ? Theme.c.warm : Theme.c.line; Behavior on width { enabled: Theme.motion; Spring {} } }
        }
        Item { width: 6; height: 1 }
        Txt { kind: "label"; color: Theme.c.soft; font.features: { "tnum": 1 } text: "Question " + Math.min(Coach.mock_size, Coach.mock_answers.length + 1) + " of " + Coach.mock_size }
        Txt { kind: "label"; color: Theme.c.faint; font.features: { "tnum": 1 } text: page.clock(page.spent) }
    }
    Item {
        visible: !page.over && (!page.choosing || opacity > 0)
        opacity: page.choosing ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } }
        layer { enabled: opacity > 0 && opacity < 1; sourceRect: Qt.rect(0, -20, width, height + 44) }      // it fades as one picture
        width: parent.width; height: card.height
        // The cards that come next, just visible underneath.
        Repeater { model: 2; Rectangle { required property int index; x: 14 * (2 - index); width: parent.width - x * 2; height: 40; y: card.height - 40 + 7 * (2 - index); radius: Theme.radius + 4; color: Qt.tint(Theme.c.bg, Qt.alpha(Theme.c.hero, Theme.c.dark ? 0.5 + 0.3 * index : Theme.c.plump ? 0.5 + 0.3 * index : 0.2 + 0.18 * index)); border { width: Theme.c.dark ? 1 : 0; color: Theme.c.heroLine } } }
        Rectangle {
            id: card
            // Room for two lines, so the page below stays where it is from question to question. Once there is
            // something to read about the answer, the question makes room for it.
            width: parent.width; height: Math.max(page.judged ? 104 : page.roomy ? 172 : 148, inside.implicitHeight + (page.judged ? 36 : 58))
            Behavior on height { enabled: Theme.motion && page.judged; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
            radius: Theme.c.plump ? 32 : 20; color: Theme.c.hero; border { width: 1; color: Theme.c.heroLine }
            transform: Translate { id: slide }
            Column {
                id: inside
                x: 28; y: Math.max(page.judged ? 14 : 26, (card.height - height) / 2 - (page.judged ? 0 : 4)); width: parent.width - 56; spacing: page.judged ? 7 : 12
                transform: Translate { id: lines }
                Txt { id: topic; text: Coach.question.topic === "Yours" ? "Your question" : Coach.question.topic; kind: "label"; color: Theme.c.heroMark }
                Even { id: ask; width: parent.width - 116; text: Coach.question.text; kind: "title"; color: Theme.c.heroInk; font.pixelSize: page.asks }
            }
        }
        Rectangle {
            // The question that was just answered slides off the pile. The next one lies under it.
            id: gone
            property string head: ""
            property string line: ""
            visible: deal.running
            width: parent.width; height: card.height; radius: card.radius
            color: Theme.c.hero; border { width: 1; color: Theme.c.heroLine }
            transform: Translate { id: away }
            Column {
                id: old
                x: 28; y: Math.max(26, (gone.height - height) / 2 - 4); width: parent.width - 56; spacing: 12
                Txt { text: gone.head; kind: "label"; color: Theme.c.heroMark }
                Even { width: parent.width - 116; text: gone.line; kind: "title"; color: Theme.c.heroInk; font.pixelSize: page.asks }
            }
            Connections { target: ask; function onTextChanged() { if (Theme.motion && gone.line && !page.dealt) { deal.stop(); deal.start() } else page.keep() } }
            Component.onCompleted: page.keep()
            SequentialAnimation {
                id: deal
                ParallelAnimation {
                    NumberAnimation { target: away; property: "x"; from: 0; to: -56; duration: 230; easing.type: Easing.InOutQuad }
                    SequentialAnimation {
                        PropertyAction { target: gone; property: "opacity"; value: 1 }
                        PauseAnimation { duration: 90 }
                        NumberAnimation { target: gone; property: "opacity"; to: 0; duration: 140 }
                    }
                    // One question at a time is readable: the old words go before the new ones come.
                    NumberAnimation { target: old; property: "opacity"; from: 1; to: 0; duration: 90 }
                    SequentialAnimation {
                        PropertyAction { target: inside; property: "opacity"; value: 0 }
                        PropertyAction { target: lines; property: "y"; value: 9 }
                        PauseAnimation { duration: 80 }
                        ParallelAnimation {
                            NumberAnimation { target: inside; property: "opacity"; to: 1; duration: 200; easing.type: Easing.OutCubic }
                            NumberAnimation { target: lines; property: "y"; to: 0; duration: 320; easing.type: Easing.OutCubic }
                        }
                    }
                    SequentialAnimation {
                        PropertyAction { target: slide; property: "y"; value: 7 }
                        PauseAnimation { duration: 90 }
                        NumberAnimation { target: slide; property: "y"; to: 0; duration: 330; easing.type: Easing.OutBack }
                    }
                }
                ScriptAction { script: page.keep() }
            }
        }
        Bauble { id: gold; anchors { right: parent.right; rightMargin: 128 } size: 15; reach: 26; Connections { target: ask; function onTextChanged() { gold.swing() } } }
        Puff {
            id: coach
            anchors { right: parent.right; top: parent.top; margins: page.judged ? 12 : 18; rightMargin: 22 }
            size: page.judged ? 68 : page.roomy ? 92 : 76; level: Coach.level
            property bool cheer: false
            Connections { target: page; function onJudgedChanged() { if (page.judged) { coach.cheer = true; calm.restart() } } }
            Timer { id: calm; interval: 2600; onTriggered: coach.cheer = false }
            mode: Coach.problem ? "worried" : cheer ? "success" : ({ recording: "listening", writing: "thinking", thinking: "thinking" })[Coach.phase] ?? "idle"
        }
    }
    Item { width: 1; height: 2 }
    Notice { id: trouble; onProblemChanged: if (problem) Qt.callLater(page.show_trouble); width: parent.width; warm: Coach.problem?.kind === "no_models"; problem: Coach.problem?.kind === "no_models" && Models.busy ? { title: "Recording works when the download ends", fix: Models.detail + ". You can type your answer meanwhile.", kind: "wait" } : Coach.problem?.kind === "no_models" && Models.ready ? null : Coach.problem; action: Coach.problem?.kind === "no_key" ? "Add a key" : Coach.problem?.kind === "bad_key" ? "Check the key" : Coach.problem?.kind === "no_model" ? "Check settings" : Coach.problem?.kind === "no_models" ? (Models.busy ? "" : Models.paused ? "Carry on" : "Download") : ["limit", "server", "timeout"].includes(Coach.problem?.kind) ? "Switch provider" : ""; onActed: if (Coach.problem.kind === "no_models") Models.start(); else if ((Coach.problem.kind === "no_key" || Coach.problem.kind === "no_model") && Accounts.stt_cloud && !Accounts.stt_ready) Window.window.open("settings.listening"); else Window.window.open("settings.accounts") }
    Item {
        width: parent.width
        height: say.height
        visible: !page.judged && !page.over && (!page.choosing || opacity > 0)
        opacity: page.choosing ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } }
        Area {
            id: say
            width: parent.width; least: page.field; most: Math.max(220, page.field); visible: Coach.phase !== "recording"; enabled: !page.working; radius: 20; roomy: true
            name: "Your answer"; placeholder: "Press Record and say it the way you would in the room, or type it here."; onEdited: Coach.draft(text); onHanded: page.hand_in()
        }
        Pane {
            id: recorder
            visible: Coach.phase === "recording"
            width: parent.width; height: say.height; color: Theme.c.raised
            VoiceGlow { anchors.fill: parent; surface: recorder.color; on: Coach.phase === "recording"; level: Coach.level }
            Row {
                x: 16; y: 20; width: parent.width - long_.width - 48; spacing: 11
                Icon { name: "mic"; size: 18; color: Theme.c.brand; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    width: parent.width - 29; spacing: 2
                    Txt { text: Coach.level > 0.06 ? "Hearing you" : "Go ahead, I'm listening"; kind: "strong" }
                    Txt { width: parent.width; maximumLineCount: 3; elide: Text.ElideLeft; text: Accounts.stt_cloud && Coach.answer.trim() ? Coach.answer : Accounts.stt_private ? "Take your time. The sound itself is not saved." : "Take your time. " + Accounts.stt_label + " writes along."; kind: "small" }
                }
            }
            Txt {
                // How long this recording is. It stops by itself after three minutes, and says so.
                id: long_
                property int count: 0
                anchors { right: parent.right; rightMargin: 18 } y: 20
                kind: "label"; color: Theme.c.soft; font.features: { "tnum": 1 } text: page.clock(count)
                Accessible.name: count + " seconds recorded"
                Timer { interval: 1000; repeat: true; running: Coach.phase === "recording"; onRunningChanged: if (running) long_.count = 0; onTriggered: long_.count++ }
            }
        }
    }
    WorkCard {
        // What the coach does with the answer, until the first words about it arrive.
        width: parent.width
        visible: Coach.phase === "thinking" && !page.judged && !page.over && !page.choosing && !Coach.mock
        title: "Reading your answer"
        steps: ["What worked", "What to change", "Try saying"].map(text => ({ text: text, done: false }))
    }
    Row {
        id: buttons
        visible: !page.judged && !page.over && (!page.choosing || opacity > 0) && (Coach.phase !== "thinking" || Coach.mock)
        opacity: page.choosing ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } }
        spacing: 9; add: PopIn {}
        move: MakeRoom {}
        Push { text: Coach.phase === "recording" ? "Stop and write it down" : Coach.phase === "opening" ? "Opening the microphone" : Coach.phase === "writing" ? "Writing it down" : say.text ? "Record more" : "Record"; icon: Coach.phase === "recording" ? "square" : "mic"; kind: Coach.phase === "recording" || !say.text ? "main" : "plain"; busy: Coach.phase === "writing" || Coach.phase === "opening"; doing: Coach.phase === "opening" ? "connecting" : "composing"; enabled: Coach.phase !== "thinking"; onClicked: Coach.record() }
        Push { visible: Coach.phase !== "recording"; text: Coach.phase === "thinking" ? "Reading your answer" : !Coach.mock ? "Check my answer" : Coach.mock_answers.length + 1 < Coach.mock_size ? "Next question" : "Finish"; icon: Coach.mock ? "" : "check"; next: Coach.mock; kind: say.text ? "main" : "plain"; enabled: say.text.trim() !== "" && Coach.phase !== "writing" && Coach.phase !== "opening"; busy: Coach.phase === "thinking"; hint: "Ctrl + Enter"; onClicked: page.hand_in() }
        Push { visible: Coach.mock && Coach.phase !== "recording" && !say.text.trim(); text: "Skip this one"; kind: "ghost"; next: true; enabled: !page.working; onClicked: { page.spent = 0; Coach.skip(); page.to_answer() } }
        Push { visible: !Coach.mock; text: "Another question"; kind: "ghost"; next: true; enabled: !page.working; onClicked: { Coach.next(); page.to_answer() } }
    }
    Before { id: before; width: parent.width; opacity: page.choosing ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } } visible: !Coach.mock && !page.over && (!page.choosing || opacity > 0) && ["ready", "opening", "recording"].includes(Coach.phase) && entries.length > 0; entries: Coach.earlier }
    Summary { visible: page.over; width: parent.width }
    Column {
        id: result
        visible: page.judged && (!page.choosing || opacity > 0)
        opacity: page.choosing ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } }
        width: parent.width; spacing: 18
        Item {
            // One line of what was said. The rest unfolds on request, because the person knows it already.
            width: parent.width; height: Math.max(34, mine.height + 13)
            Txt { id: said; anchors.baseline: mine.baseline; text: "You said"; kind: "label"; color: Theme.c.faint; wrapMode: Text.NoWrap }
            Txt { id: mine; property bool all: false; x: said.width + 14; y: 6; width: parent.width - x - (all_.visible ? all_.width + 10 : 0); text: all ? Coach.answer : Coach.answer.replace(/\s+/g, " "); color: Theme.c.soft; maximumLineCount: all ? 1000 : 1; elide: Text.ElideRight }
            Push { id: all_; visible: mine.truncated || mine.all; anchors.right: parent.right; small: true; kind: "ghost"; text: mine.all ? "Show less" : "Show all"; icon: mine.all ? "chevron-up" : "chevron-down"; onClicked: mine.all = !mine.all }
        }
        Verdict { width: parent.width; found: Coach.feedback; shown: page.judged; whole: Coach.phase === "feedback"; cover: Coach.question.cover }
        // After the cards, so nothing jumps while the feedback is still arriving.
        Rise {
            width: parent.width; order: 6; shown: Coach.phase === "feedback"; visible: shown
            Row {
                id: further
                spacing: 9
                Push { id: onward; text: "Next question"; kind: "main"; next: true; onClicked: { Coach.next(); page.to_answer() } }
                Push { text: "Say it again"; icon: "rotate-ccw"; onClicked: { Coach.again(); page.to_answer() } }
            }
        }
    }
    // Room to scroll the question away completely when both don't fit.
    Item { visible: page.judged && result.y + result.height + 60 > page.height; width: 1; height: Math.max(0, page.height - result.height - 32 - page.lead) }
}
