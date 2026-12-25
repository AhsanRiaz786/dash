import QtQuick
import Dash

Scroll {
    id: page
    most: 700
    readonly property bool working: Coach.phase === "writing" || Coach.phase === "thinking"
    readonly property bool judged: Coach.phase === "feedback" || (Coach.phase === "thinking" && !!Coach.feedback.worked)
    Connections { target: Coach; function onChanged() { if (say.text !== Coach.answer && Coach.phase !== "recording" && Coach.answer) say.text = Coach.answer; if (!Coach.answer && Coach.phase === "ready" && !Coach.problem && !say.input.activeFocus) say.text = "" } }
    Component.onDestruction: if (Coach.phase === "recording") Coach.next()

    Column {
        width: parent.width; spacing: 5
        Txt { text: "Practice"; kind: "display"; font.pixelSize: 30 }
        Txt { width: parent.width; text: "Answer out loud or in writing. Dash tells you what worked and what to change."; color: Theme.c.soft }
    }
    Flow {
        width: parent.width; spacing: 7
        Repeater {
            model: ["", ...Coach.topics]
            Pill { required property string modelData; text: modelData || "Everything"; chosen: Coach.topic === modelData; onClicked: Coach.pick(modelData) }
        }
    }
    Item {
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
                Txt { text: Coach.question.topic; kind: "label"; color: "#FF8A57" }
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
    Notice { width: parent.width; problem: Coach.problem; action: Coach.problem?.kind === "no_key" || Coach.problem?.kind === "bad_key" ? "Check the key" : Coach.problem?.kind === "no_models" ? "Get them" : ""; onActed: Window.window.open(Coach.problem.kind === "no_models" ? "settings.listening" : "settings.accounts") }
    Item {
        width: parent.width
        height: Coach.phase === "recording" ? 118 : say.height
        visible: !page.judged
        Area {
            id: say
            width: parent.width; visible: Coach.phase !== "recording"; enabled: !page.working
            name: "Your answer"; placeholder: "Press Record and say it the way you would in the room, or type it here."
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
        visible: !page.judged
        spacing: 9
        Push { text: Coach.phase === "recording" ? "Stop and write it down" : Coach.phase === "writing" ? "Writing it down" : say.text ? "Record more" : "Record"; icon: Coach.phase === "recording" ? "square" : "mic"; kind: Coach.phase === "recording" ? "warm" : say.text ? "plain" : "main"; busy: Coach.phase === "writing"; enabled: Coach.phase !== "thinking"; onClicked: Coach.record() }
        Push { visible: Coach.phase !== "recording"; text: Coach.phase === "thinking" ? "Reading your answer" : "Get feedback"; icon: "check"; kind: say.text ? "main" : "plain"; enabled: say.text.trim() !== "" && Coach.phase !== "writing"; busy: Coach.phase === "thinking"; onClicked: Coach.submit(say.text) }
        Push { text: "Another question"; kind: "ghost"; next: true; enabled: !page.working; onClicked: { say.text = ""; Coach.next() } }
    }
    Column {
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
        Txt { width: parent.width; kind: "small"; text: "A strong answer covers: " + Coach.question.cover }
        Row {
            spacing: 9
            Push { text: "Next question"; kind: "main"; next: true; onClicked: { say.text = ""; Coach.next() } }
            Push { text: "Answer it again"; icon: "rotate-ccw"; onClicked: { say.text = ""; Coach.again() } }
        }
    }
}
