import QtQuick
import Dash

Scroll {
    id: page
    readonly property bool working: Coach.phase === "writing" || Coach.phase === "thinking"
    readonly property bool judged: Coach.phase === "feedback" || (Coach.phase === "thinking" && !!Coach.feedback.worked)
    // The bridge keeps the draft, so it survives a look at another page.
    Connections { target: Coach; function onChanged() { if (say.text !== Coach.answer) say.text = Coach.answer } }
    onJudgedChanged: if (judged) reveal(result)
    Component.onCompleted: say.text = Coach.answer
    readonly property bool over: Coach.phase === "summary"
    property bool adding: false
    property bool asking: false
    property int size: 5
    property int spent: 0
    function clock(seconds) { return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0") }
    function hand_in() { page.spent = 0; Coach.submit(say.text) }
    Timer { interval: 1000; repeat: true; running: Coach.mock && !page.over; onRunningChanged: page.spent = 0; onTriggered: page.spent++ }
    Component.onDestruction: Coach.drop()

    Item {
        width: parent.width; height: heads.height
        Column {
            id: heads
            width: parent.width - side.width - 20; spacing: 5
            Txt { text: Coach.mock ? "Mock interview" : "Practice"; kind: "display"; font.pixelSize: 30 }
            Txt { width: parent.width; color: Theme.c.soft; text: page.over ? "Here is what the coach thought of each answer." : Coach.mock ? "Answer each question. The feedback waits until the end." : "Answer out loud or in writing. Dash tells you what worked and what to change." }
        }
        Row {
            id: side
            anchors { right: parent.right; top: parent.top; topMargin: 3 }
            spacing: 9
            Push { visible: !Coach.mock; text: "Mock interview"; icon: "users"; onClicked: { page.adding = false; page.asking = !page.asking } }
            Push { visible: Coach.mock && !page.over; text: "Leave"; icon: "x"; kind: "ghost"; onClicked: Coach.leave_mock() }
        }
    }
    Fold { width: parent.width; open: page.asking && !Coach.mock
    Panel {
        width: parent.width
        Item {
            width: parent.width; height: 42
            Column {
                anchors { left: parent.left; right: many.left; rightMargin: 14; verticalCenter: parent.verticalCenter }
                Txt { text: "How many questions?"; kind: "strong" }
                Txt { width: parent.width; text: Coach.topic ? "From " + (Coach.topic === "Yours" ? "your own questions" : Coach.topic) + "." : "A mix of everything."; kind: "small" }
            }
            Segments { id: many; anchors { right: begin.left; rightMargin: 12; verticalCenter: parent.verticalCenter } name: "How many questions"; value: String(page.size); options: ["3", "5", "8"].map(n => ({ id: n, label: n })); onPicked: id => page.size = Number(id) }
            Push { id: begin; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: "Begin"; kind: "main"; next: true; onClicked: { page.asking = false; Coach.start_mock(page.size) } }
        }
    } }
    Flow {
        visible: !Coach.mock
        width: parent.width; spacing: 7
        Repeater {
            model: ["", ...Coach.topics, ...(Coach.own.length ? ["Yours"] : [])]
            Pill { required property string modelData; text: modelData === "Yours" ? "Your questions" : modelData || "Everything"; chosen: Coach.topic === modelData; onClicked: Coach.pick(modelData) }
        }
        Pill { text: page.adding ? "Close" : "Add your own"; icon: page.adding ? "x" : "plus"; onClicked: { page.asking = false; page.adding = !page.adding } }
    }
    Fold { width: parent.width; open: page.adding && !Coach.mock; OwnQuestions { width: parent.width; onAdded: page.adding = false } }
    Row {
        // One dash per question. The current one is longer.
        visible: Coach.mock && !page.over
        spacing: 7
        Repeater {
            model: Coach.mock_size
            Rectangle { required property int index; readonly property int now: Coach.mock_answers.length; width: index === now ? 44 : 22; height: 5; radius: 2.5; anchors.verticalCenter: parent.verticalCenter; color: index < now ? Theme.c.brand : index === now ? Theme.c.warm : Theme.c.line; Behavior on width { enabled: Theme.motion; SpringAnimation { spring: 4; damping: 0.4 } } }
        }
        Item { width: 6; height: 1 }
        Txt { kind: "label"; color: Theme.c.soft; font.features: { "tnum": 1 } text: "Question " + Math.min(Coach.mock_size, Coach.mock_answers.length + 1) + " of " + Coach.mock_size + ",  " + page.clock(page.spent) }
    }
    Item {
        visible: !page.over
        width: parent.width; height: card.height
        // The cards that come next, just visible underneath.
        Repeater { model: 2; Rectangle { required property int index; x: 14 * (2 - index); width: parent.width - x * 2; height: 40; y: card.height - 40 + 7 * (2 - index); radius: Theme.radius + 4; color: Theme.c.panel; border { width: 1; color: Theme.c.line } } }
        Rectangle {
            id: card
            width: parent.width; height: Math.max(118, inside.implicitHeight + 58)
            radius: 20; color: Theme.day.deep; border { width: 1; color: Theme.night.line }
            transform: [Translate { id: slide }, Rotation { id: tilt; origin.x: card.width / 2; origin.y: card.height * 2 }]
            Column {
                id: inside
                x: 28; y: 28; width: parent.width - 56; spacing: 12
                CoachFace {
                    parent: card
                    anchors { right: parent.right; top: parent.top; margins: 24 }
                    size: 58; level: Coach.level
                    mode: ({ recording: "listening", writing: "working", thinking: "working", feedback: "pleased" })[Coach.phase] ?? "idle"
                }
                Txt { text: Coach.question.topic === "Yours" ? "Your question" : Coach.question.topic; kind: "label"; color: "#FF8A57" }
                Txt { id: ask; width: parent.width - 84; text: Coach.question.text; kind: "title"; color: "#F5F2F0"; font.pixelSize: 26 }
            }
            Connections { target: ask; function onTextChanged() { if (Theme.motion) deal.restart() } }
            SequentialAnimation {
                id: deal
                ScriptAction { script: { slide.y = 16; tilt.angle = 1.6; card.opacity = 0.2 } }
                ParallelAnimation {
                    NumberAnimation { target: slide; property: "y"; to: 0; duration: 380; easing.type: Easing.OutBack }
                    NumberAnimation { target: tilt; property: "angle"; to: 0; duration: 380; easing.type: Easing.OutBack }
                    NumberAnimation { target: card; property: "opacity"; to: 1; duration: 200 }
                }
            }
        }
    }
    Item { width: 1; height: 2 }
    Notice { width: parent.width; problem: Coach.problem; action: Coach.problem?.kind === "no_key" || Coach.problem?.kind === "bad_key" ? "Check the key" : Coach.problem?.kind === "no_models" ? (Models.busy ? "" : "Download") : ["limit", "server", "timeout"].includes(Coach.problem?.kind) ? "Switch provider" : ""; onActed: if (Coach.problem.kind === "no_models") { Models.start(); Window.window.open("settings.listening") } else Window.window.open("settings.accounts") }
    Item {
        width: parent.width
        height: Coach.phase === "recording" ? 118 : say.height
        visible: !page.judged && !page.over
        Area {
            id: say
            width: parent.width; visible: Coach.phase !== "recording"; enabled: !page.working
            name: "Your answer"; placeholder: "Press Record and say it the way you would in the room, or type it here."; onEdited: Coach.draft(text)
        }
        Panel {
            id: recorder
            visible: Coach.phase === "recording"
            width: parent.width; height: 118
            VoiceGlow { parent: recorder; anchors.fill: parent; corner: Theme.radius; reach: 60; on: Coach.phase === "recording"; level: Coach.level }
            Row {
                spacing: 11; anchors.verticalCenter: parent.verticalCenter
                Icon { name: "mic"; size: 18; color: Theme.c.brand; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    Txt { text: Coach.level > 0.06 ? "Hearing you" : "Go ahead, I'm listening"; kind: "strong" }
                    Txt { text: "Take your time. The sound itself is not saved."; kind: "small" }
                }
            }
        }
    }
    Row {
        visible: !page.judged && !page.over
        spacing: 9
        Push { text: Coach.phase === "recording" ? "Stop and write it down" : Coach.phase === "writing" ? "Writing it down" : say.text ? "Record more" : "Record"; icon: Coach.phase === "recording" ? "square" : "mic"; kind: Coach.phase === "recording" ? "warm" : say.text ? "plain" : "main"; busy: Coach.phase === "writing"; enabled: Coach.phase !== "thinking"; onClicked: Coach.record() }
        Push { visible: Coach.phase !== "recording"; text: Coach.phase === "thinking" ? "Reading your answer" : !Coach.mock ? "Get feedback" : Coach.mock_answers.length + 1 < Coach.mock_size ? "Next question" : "Finish"; icon: Coach.mock ? "" : "check"; next: Coach.mock; kind: say.text ? "main" : "plain"; enabled: say.text.trim() !== "" && Coach.phase !== "writing"; busy: Coach.phase === "thinking"; onClicked: page.hand_in() }
        Push { visible: !Coach.mock; text: "Another question"; kind: "ghost"; next: true; enabled: !page.working; onClicked: Coach.next() }
    }
    Summary { visible: page.over; width: parent.width }
    Column {
        id: result
        visible: page.judged
        width: parent.width; spacing: 12
        Repeater {
            model: [["worked", "What worked", "check", "brand"], ["improve", "What to change", "pencil", "warm"], ["try", "Try saying", "message-circle", "brand"]]
            Rise {
                id: part
                required property var modelData
                required property int index
                width: parent.width; order: index * 2; shown: page.judged
                visible: !!Coach.feedback[modelData[0]]
                Panel {
                    width: part.width
                    Chip { id: chip; name: part.modelData[2]; tone: part.modelData[3] === "warm" ? Theme.c.warmInk : Theme.c.brand }
                    Column {
                        x: 40; width: parent.width - 40; spacing: 3
                        Txt { text: part.modelData[1]; kind: "strong" }
                        Txt { width: parent.width; text: Coach.feedback[part.modelData[0]] ?? ""; color: Theme.c.soft; font.italic: part.index === 2 }
                    }
                }
            }
        }
        // After the cards, so nothing jumps while the feedback is still arriving.
        Rise {
            width: parent.width; order: 6; shown: Coach.phase === "feedback"; visible: shown
            Column {
                width: parent.width; spacing: 12
                Txt { visible: !!Coach.question.cover; width: parent.width; kind: "small"; text: "A strong answer covers: " + (Coach.question.cover ?? "") }
                Row {
                    spacing: 9
                    Push { text: "Next question"; kind: "main"; next: true; onClicked: Coach.next() }
                    Push { text: "Answer it again"; icon: "rotate-ccw"; onClicked: Coach.again() }
                }
            }
        }
    }
}
