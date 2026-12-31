import QtQuick
import Dash

// A conversation with Dash about the person's meetings, documents and anything else. The earlier ones are in the menu.
Item {
    id: page
    readonly property real edge: Math.max(narrow ? 14 : 36, (width - all) / 2)      // the same left edge as every other page
    readonly property bool narrow: width < 520           // in the small window
    readonly property real all: Math.min(width - (narrow ? 28 : 72), width > 1120 ? 920 : 760)
    readonly property var turn: Live.turn
    readonly property bool busy: ["thinking", "writing"].includes(turn?.status ?? "")
    readonly property bool fresh: lines.count === 0
    readonly property bool met: Notes.items.some(one => one.written)
    readonly property bool one: Live.scope.kind === "meeting"
    readonly property var ideas: one ? ["Write a follow-up mail", "What did I promise?", "Sum it up in three lines"]
        : met ? ["What do I still have to do?", "What did we decide last time?", "Write a mail about my last meeting"]
        : Docs.items.length ? ["Sum up my documents", "What stands out in my documents?"] : ["How do I say no to extra work?", "Help me plan my day"]

    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }
    Connections { target: page.Window.window; function onResumed() { page.Window.window.put(type.input); Qt.callLater(() => { talk.following = null; talk.contentY = talk.end }) } }
    Connections { target: Live; function onAsked() { Qt.callLater(() => { const last = lines.last(); if (last) talk.reveal(last) }) } function onDraft_sent() { type.text = "" } }
    Component.onCompleted: {
        Past.refresh(); Notes.refresh()
        // What was being talked about a moment ago is still there.
        Live.pick_up()
        type.put(Live.draft)
        Qt.callLater(() => { talk.contentY = talk.end; page.Window.window?.rest(type.input) })
    }

    Item {
        id: top
        x: page.edge; y: 30; width: page.all; height: 44; z: 2
        RollText { arrive: true; text: "Ask"; kind: "display"; font.pixelSize: 30; anchors.verticalCenter: parent.verticalCenter }
        Row {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 6
            // The menu has both while it is open.
            readonly property bool alone: page.Window.window?.menuless ?? false
            Push { visible: !page.fresh && parent.alone; small: true; icon: "plus"; text: "New chat"; onClicked: page.Window.window.begin() }
            Push { visible: parent.alone && Past.chats.length > 0; small: true; kind: "ghost"; icon: "history"; text: "Earlier"; onClicked: Window.window.open("history") }
            IconPush { visible: !page.narrow && (page.fresh || Live.secret); size: 38; iconSize: 19; icon: "eye-off"; on: Live.secret; hint: Live.secret ? "End the unsaved chat" : "Chat without saving"; onClicked: Live.hide(!Live.secret) }
        }
    }
    Scroll {
        id: talk
        anchors { top: top.bottom; topMargin: 6; bottom: foot.top; bottomMargin: 10 }
        width: page.edge + page.all + 20
        edge: page.edge; lead: 12; spacing: 26; under: more_.visible ? more_.height + 50 : 24
        Notice {
            width: parent.width; warm: true
            problem: Accounts.ready ? null : { title: "Choose who answers", fix: "Add a key from Groq or Google. It is free and takes about two minutes.", kind: "no_key" }
            action: "Add a key"; onActed: Window.window.open("settings.accounts")
        }
        Item {
            visible: page.fresh
            width: parent.width; height: Math.max(hello.implicitHeight, talk.height - 30)
            Column {
                id: hello
                anchors.centerIn: parent; width: parent.width; spacing: 14
                Puff { anchors.horizontalCenter: parent.horizontalCenter; size: 92; mode: "idle" }
                Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; kind: "heading"; text: page.one ? Live.scope.title : page.met ? "Ask about your meetings" : "What do you want to know?"; maximumLineCount: 2; elide: Text.ElideRight }
                Column {
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 8
                    Repeater { model: page.ideas; Pill { required property string modelData; anchors.horizontalCenter: parent?.horizontalCenter; text: modelData; icon: "chevron-right"; onClicked: Live.ask(modelData) } }
                }
            }
        }
        Talk { id: lines; visible: count > 0; width: parent.width; onAbout: Desk.wanted("profile") }
        Flow {
            id: more_
            visible: !page.fresh && page.turn?.status === "done"
            x: 42; width: parent.width - 42; spacing: 8
            Repeater { model: Live.ready_made; Pill { required property string modelData; text: modelData; icon: "chevron-right"; onClicked: Live.refine(modelData) } }
        }
    }
    Composer {
        id: foot
        x: page.edge; width: page.all
        anchors { bottom: parent.bottom; bottomMargin: 24 }
        placeholder: page.one ? "Ask about this meeting" : ({ meetings: "Ask about your meetings", documents: "Ask about your documents" })[Live.scope.kind] ?? (page.fresh ? "Ask anything" : "Ask a follow-up question")
        working: page.busy
        light: page.turn?.status === "thinking"
        note: Live.queued ? "Goes out after this answer" : ""
        tools: [
            PlusMenu {},
            Pill { visible: Live.secret && !page.narrow; chosen: true; icon: "x"; hint: "End this chat"; text: "Not saved"; onClicked: Live.hide(false) }, IconPush { visible: Live.secret && page.narrow; chip: true; on: true; icon: "eye-off"; hint: "Not saved. Press to end this chat"; onClicked: Live.hide(false) },
            Segments {
                visible: !page.narrow && !page.one && (page.met || Docs.items.length > 0)
                small: true; name: "Answer from"; value: Live.scope.kind
                options: [{ id: "all", label: "Everything" }, { id: "meetings", label: "Meetings" }, { id: "documents", label: "Documents" }]
                onPicked: id => Live.about(id)
            },
            Pill { visible: page.one; chosen: true; icon: "x"; hint: "Ask about everything again"; text: Live.scope.title.length > 30 ? Live.scope.title.slice(0, 29).trim() + "…" : Live.scope.title; onClicked: Live.about("all") }
        ]
        aside: Switcher {}
        onQueued: Live.ask_next(text)
        onTextChanged: Live.write(text)
        onSent: page.send()
        onStopped: Live.cancel()
    }
    property alias type: foot
}
