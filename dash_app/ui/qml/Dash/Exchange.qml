import QtQuick

// One question and its answer, laid out as a conversation: the person on the right, Dash with its face on the left.
Column {
    id: root
    property var turn: null
    property var pieces: []
    property var pal: Theme.c
    property bool tools: true
    property bool current: true     // the one that can be asked again
    signal about()                  // add something about yourself
    readonly property string status: turn?.status ?? ""
    readonly property bool still: status === "thinking" || !pieces?.length && ["writing", "stopped"].includes(status)      // no words of an answer yet
    readonly property bool over: status === "done" || status === "stopped" && !still
    spacing: 16

    Item {
        width: parent.width; height: said.height
        Rectangle {
            id: said
            anchors.right: parent.right
            width: Math.min(Math.ceil(ask.implicitWidth) + 26, parent.width * 0.82); height: ask.height + 18
            radius: 16; bottomRightRadius: 4         // the corner nearest the person is tighter
            color: root.pal.chip; border { width: 1; color: root.pal.ring }
            Txt { id: ask; x: 13; y: 9; width: parent.width - 26; pal: root.pal; text: root.turn?.question ?? ""; maximumLineCount: 6; elide: Text.ElideRight }
            Connections { target: root; function onTurnChanged() { if (Theme.motion && root.status === "thinking") arrive.restart() } }
            ParallelAnimation {
                id: arrive
                NumberAnimation { target: said; property: "scale"; from: 0.94; to: 1; duration: 300; easing.type: Easing.OutBack }
                NumberAnimation { target: said; property: "opacity"; from: 0; to: 1; duration: 160 }
            }
        }
    }
    Item {
        width: parent.width; height: Math.max(32, body.height)
        Puff { size: 32; looks: false; mode: ({ thinking: "thinking", writing: "answering", failed: "worried" })[root.status] ?? "idle" }
        Column {
            id: body
            x: 42; width: parent.width - 42
            topPadding: root.still ? 0 : 6
            spacing: 12
            Item {
                visible: root.still
                width: parent.width; height: 32
                Doing {
                    anchors.verticalCenter: parent.verticalCenter
                    pal: root.pal; widest: parent.width; busy: root.still && root.status !== "stopped"
                    doing: root.turn?.source === "screen" ? "searching" : "breathing"
                    text: root.status === "stopped" ? "Stopped" : root.turn?.source === "screen" ? "Looking at the picture" : "Thinking"
                }
            }
            Answer { visible: !root.still && root.status !== "failed"; width: parent.width; pieces: root.pieces; pal: root.pal; size: 15 }
            Notice {
                id: failed
                width: parent.width; problem: root.status === "failed" ? root.turn.problem : null
                readonly property bool welcome: Window.window?.welcome ?? false      // there is one place to choose who answers
                readonly property var ways: Words.ways(problem?.kind ?? "")
                action: !root.current ? "" : welcome && ways[0][1] !== "again" ? "Go back" : ways[0][0]
                onActed: welcome && ways[0][1] !== "again" ? Desk.wanted("settings.accounts") : Words.go(ways[0][1], problem.who)
                other: !root.current || !ways[1] ? "" : !welcome ? ways[1][0] : ways[0][1] === "again" ? "Choose someone else" : ""
                onOtherActed: welcome ? Desk.wanted("settings.accounts") : Words.go(ways[1][1], problem.who)
            }
            Source { visible: root.status === "done" && file !== ""; file: root.turn?.notes ?? ""; widest: parent.width; pal: root.pal }
            Notice {
                width: parent.width; warm: true
                problem: root.status === "done" && root.turn.stranger ? { title: "Dash knows nothing about you yet", fix: "Add your résumé or a few lines about you, and answers use your own experience.", kind: "info" } : null
                action: "Add it"; onActed: root.about()
            }
            Txt { visible: !!root.turn?.unsaved; width: parent.width; pal: root.pal; kind: "small"; text: Words.unsaved }
            Txt { visible: !!root.turn?.unread; width: parent.width; pal: root.pal; kind: "small"; text: Words.unread }
            Txt { visible: !!(root.turn?.saw || root.turn?.unseen); width: parent.width; pal: root.pal; kind: "small"; text: root.turn?.saw ? Words.saw : Words.unseen }
            Row {
                visible: root.over
                height: root.tools ? 36 : 20; spacing: 8
                CopyPush { visible: root.tools; chip: true; pal: root.pal; value: root.turn?.text ?? "" }
                IconPush { visible: root.tools && root.current; chip: true; pal: root.pal; icon: "refresh-cw"; hint: "Ask again"; onClicked: Live.again() }
                Txt { anchors.verticalCenter: parent.verticalCenter; leftPadding: root.tools ? 4 : 0; pal: root.pal; kind: "small"; wrapMode: Text.NoWrap; text: root.status === "stopped" ? "Stopped" : (root.turn?.provider ?? "") + (root.turn?.cut ? " reached its length limit" : " answered in " + (root.turn?.seconds ?? 0) + " s") }
            }
        }
    }
}
