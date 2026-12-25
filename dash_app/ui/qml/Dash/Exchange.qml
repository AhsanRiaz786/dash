import QtQuick

// One question and its answer, laid out as a conversation.
Column {
    id: root
    property var turn: null
    property var pieces: []
    property var pal: Theme.c
    property bool tools: true
    signal about()                  // add something about yourself
    readonly property string status: turn?.status ?? ""
    readonly property var words: ({ thinking: turn?.source === "screen" ? "Looking at the picture" : "Thinking", writing: "Answering", failed: "No answer", stopped: "Stopped" })
    spacing: 18

    Item {
        width: parent.width; height: said.height
        Rectangle {
            id: said
            anchors.right: parent.right
            width: Math.min(ask.implicitWidth + mark.width + 45, parent.width * 0.86); height: ask.height + 24
            radius: 18; color: root.pal.tint
            // The corner nearest the person is tighter, so it reads as something said.
            Rectangle { anchors { right: parent.right; bottom: parent.bottom } width: 18; height: 18; radius: 6; color: parent.color }
            Icon { id: mark; x: 16; y: 14; name: ({ voice: "audio-lines", text: "mouse-pointer-2", screen: "scan", typed: "message-circle" })[root.turn?.source] ?? "audio-lines"; size: 16; color: root.pal.brand }
            Txt { id: ask; anchors { left: mark.right; leftMargin: 11; right: parent.right; rightMargin: 18 } y: 12; pal: root.pal; text: root.turn?.question ?? ""; font.weight: Font.Medium; maximumLineCount: 6; elide: Text.ElideRight }
            Connections { target: root; function onTurnChanged() { if (Theme.motion && root.status === "thinking") arrive.restart() } }
            ParallelAnimation {
                id: arrive
                NumberAnimation { target: said; property: "scale"; from: 0.94; to: 1; duration: 300; easing.type: Easing.OutBack }
                NumberAnimation { target: said; property: "opacity"; from: 0; to: 1; duration: 160 }
            }
        }
    }
    Column {
        width: parent.width; spacing: 9
        Row {
            height: 30; spacing: 11
            Orb { mode: ({ thinking: "thinking", writing: "writing" })[root.status] ?? "rest"; side: 24; ink: root.pal.brand; anchors.verticalCenter: parent.verticalCenter }
            Status {
                anchors.verticalCenter: parent.verticalCenter
                pal: root.pal; busy: root.status === "thinking" || root.status === "writing"
                color: busy ? root.pal.soft : root.pal.faint
                text: root.words[root.status] ?? (root.turn?.provider ?? "") + (root.turn?.cut ? " reached its length limit" : " answered in " + (root.turn?.seconds ?? 0) + " s")
            }
        }
        Answer { width: parent.width; pieces: root.pieces; pal: root.pal; size: 15 }
        Notice { width: parent.width; problem: root.status === "failed" ? root.turn.problem : null; 
            readonly property bool locked: ["bad_key", "no_key", "no_model"].includes(problem?.kind)     // asking again cannot help
            readonly property bool welcome: Window.window?.welcome ?? false
            action: locked ? (welcome ? "Go back" : problem.kind === "no_key" ? "Add a key" : problem.kind === "no_model" ? "Choose a model" : "Check the key") : "Ask again"
            onActed: if (locked) Desk.wanted("settings.accounts"); else Live.again()
            other: locked || problem?.kind === "offline" ? "" : welcome ? "Choose someone else" : "Switch provider"
            onOtherActed: Desk.wanted("settings.accounts")
        }
        Source { visible: root.status === "done" && file !== ""; file: root.turn?.notes ?? ""; widest: parent.width; pal: root.pal }
        Notice {
            width: parent.width; warm: true
            problem: root.status === "done" && root.turn.stranger ? { title: "Dash knows nothing about you yet", fix: "Add your résumé or a few lines about you, and answers use your own experience.", kind: "info" } : null
            action: "Add it"; onActed: root.about()
        }
        Txt { visible: !!root.turn?.unsaved; width: parent.width; pal: root.pal; kind: "small"; text: Words.unsaved }
        Txt { visible: !!root.turn?.unread; width: parent.width; pal: root.pal; kind: "small"; text: Words.unread }
        Row {
            visible: root.tools && root.status === "done"
            x: -8; spacing: 2
            CopyPush { value: root.turn?.text ?? "" }
            IconPush { icon: "refresh-cw"; hint: "Ask again"; size: 32; iconSize: 15; onClicked: Live.again() }
            IconPush { visible: Live.count > 1; icon: "chevron-left"; hint: "Earlier answer"; size: 32; enabled: Live.index > 0; onClicked: Live.move(-1) }
            IconPush { visible: Live.count > 1; icon: "chevron-right"; hint: "Later answer"; size: 32; enabled: Live.index < Live.count - 1; onClicked: Live.move(1) }
        }
    }
}
