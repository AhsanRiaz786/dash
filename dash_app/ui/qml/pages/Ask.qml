import QtQuick
import Dash

// A conversation with Dash about the person's meetings, documents and anything else, beside the earlier ones.
Item {
    id: page
    readonly property real edge: Math.max(36, (width - all) / 2)      // the same left edge as every other page
    readonly property real all: Math.min(width - 72, width > 1120 ? 920 : 760)
    readonly property bool roomy: all >= 700 && Past.chats.length > 0
    readonly property real wide: roomy ? all - 234 : all
    readonly property var turn: Live.turn
    readonly property bool busy: ["thinking", "writing"].includes(turn?.status ?? "")
    readonly property bool fresh: talks.count === 0
    readonly property bool met: Notes.items.some(one => one.written)
    readonly property bool one: Live.scope.kind === "meeting"
    readonly property var ideas: one ? ["Write a follow-up mail", "What did I promise?", "Sum it up in three lines"]
        : met ? ["What do I still have to do?", "What did we decide last time?", "Write a mail about my last meeting"]
        : Docs.items.length ? ["Sum up my documents", "What stands out in my documents?"] : ["How do I say no to extra work?", "Help me plan my day"]

    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }
    function open(id) { if (Live.carry_on(id)) { Past.refresh(); Qt.callLater(() => talk.glideTo(talk.end)) } else Window.window.say("Your history is busy. Try again in a moment.", "triangle-alert") }
    function begin() { Live.clear(); type.input.forceActiveFocus() }
    // Only what changed is built again, so the answers that stay do not move.
    function match() {
        const now = Live.thread
        let n = 0
        while (n < talks.count && n < now.length && talks.get(n).number === now[n]) n++
        if (talks.count > n) talks.remove(n, talks.count - n)
        for (; n < now.length; n++) talks.append({ number: now[n] })
    }
    ListModel { id: talks }
    Connections { target: Live; function onKept_changed() { page.match() } function onAsked() { Qt.callLater(() => { const last = lines.itemAt(lines.count - 1); if (last) talk.reveal(last) }) } function onDraft_sent() { type.text = "" } }
    Component.onCompleted: {
        Past.refresh(); Notes.refresh()
        // What was being talked about a moment ago is still there.
        Live.pick_up()
        match()
        type.put(Live.draft)
        Qt.callLater(() => { talk.contentY = talk.end; page.Window.window?.rest(type.input) })
    }

    Item {
        id: top
        x: page.edge; y: 30; width: page.wide; height: 44; z: 2
        RollText { arrive: true; text: "Ask"; kind: "display"; font.pixelSize: 30; anchors.verticalCenter: parent.verticalCenter }
        Row {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 6
            Push { visible: !page.fresh; small: true; icon: "plus"; text: "New chat"; onClicked: page.begin() }
            Push { visible: !page.roomy && Past.chats.length > 0; small: true; kind: "ghost"; icon: "history"; text: "Earlier"; onClicked: Window.window.open("history") }
        }
    }
    Scroll {
        id: talk
        anchors { top: top.bottom; topMargin: 6; bottom: foot.top; bottomMargin: 10 }
        width: page.edge + page.wide + 20
        edge: page.edge; lead: 12; spacing: 26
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
        Repeater {
            id: lines
            model: talks
            Rise {
                id: line
                required property int number
                readonly property bool current: page.turn?.id === number
                readonly property var old: { Live.thread; return Live.read(number) }
                width: parent.width; rise: 14
                Exchange { width: parent.width; thread: true; current: line.current; turn: line.current ? page.turn : line.old; pieces: line.current ? Live.pieces : line.old.pieces; onAbout: Desk.wanted("documents") }
            }
        }
        Flow {
            visible: !page.fresh && page.turn?.status === "done"
            x: 42; width: parent.width - 42; spacing: 8
            Repeater { model: Live.ready_made; Pill { required property string modelData; text: modelData; icon: "chevron-right"; onClicked: Live.refine(modelData) } }
        }
    }
    Composer {
        id: foot
        x: page.edge; width: page.wide
        anchors { bottom: parent.bottom; bottomMargin: 24 }
        placeholder: page.one ? "Ask about this meeting" : ({ meetings: "Ask about your meetings", documents: "Ask about your documents" })[Live.scope.kind] ?? (page.fresh ? "Ask anything" : "Ask a follow-up question")
        working: page.busy
        light: page.turn?.status === "thinking"
        note: Live.queued ? "Goes out after this answer" : ""
        tools: [
            Segments {
                visible: !page.one && (page.met || Docs.items.length > 0)
                small: true; name: "Answer from"; value: Live.scope.kind
                options: [{ id: "all", label: "Everything" }, { id: "meetings", label: "Meetings" }, { id: "documents", label: "Documents" }]
                onPicked: id => Live.about(id)
            },
            Pill { visible: page.one; chosen: true; icon: "x"; hint: "Ask about everything again"; text: Live.scope.title.length > 30 ? Live.scope.title.slice(0, 29).trim() + "…" : Live.scope.title; onClicked: Live.about("all") }
        ]
        onQueued: Live.ask_next(text)
        onTextChanged: Live.write(text)
        onSent: page.send()
        onStopped: Live.cancel()
    }
    property alias type: foot

    Item {
        id: side
        visible: page.roomy
        x: page.edge + page.wide + 24; width: 210
        anchors { top: parent.top; topMargin: 30; bottom: parent.bottom; bottomMargin: 24 }
        Txt { id: name; height: 44; verticalAlignment: Text.AlignVCenter; leftPadding: 12; text: "Earlier chats"; kind: "label"; color: Theme.c.faint }
        ListView {
            id: chats
            anchors { top: name.bottom; topMargin: 6; bottom: more.top; bottomMargin: 8; left: parent.left; right: parent.right }
            clip: true; spacing: 2; boundsBehavior: Flickable.StopAtBounds
            readonly property string sign: JSON.stringify(Past.chats)
            onSignChanged: { const y = contentY; model = JSON.parse(sign); forceLayout(); contentY = Math.max(0, Math.min(y, contentHeight - height)) }
            delegate: Column {
                id: chat
                required property var modelData
                required property int index
                readonly property bool on: talks.count > 0 && Live.chat > 0 && Live.chat === modelData.chat
                width: chats.width
                Txt { visible: chat.index === 0 || chats.model[chat.index - 1]?.day !== chat.modelData.day; leftPadding: 12; topPadding: chat.index ? 12 : 0; bottomPadding: 4; text: chat.modelData.day; kind: "small" }
                Item {
                    id: box
                    width: parent.width; height: 38
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Button
                    Accessible.name: chat.modelData.title
                    Accessible.onPressAction: page.open(chat.modelData.id)
                    Keys.onReturnPressed: page.open(chat.modelData.id)
                    Keys.onSpacePressed: page.open(chat.modelData.id)
                    scale: press.pressed ? 0.97 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
                    FocusRing { target: box; radius: 13 }
                    HoverHandler { id: over }
                    Rectangle { anchors.fill: parent; radius: 11; color: chat.on ? Theme.c.picked : Theme.c.ink; opacity: chat.on ? 1 : over.hovered ? 0.06 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } } }
                    MouseArea { id: press; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.open(chat.modelData.id) }
                    Txt { anchors { left: parent.left; leftMargin: 12; right: bin.visible ? bin.left : parent.right; rightMargin: bin.visible ? 2 : 12; verticalCenter: parent.verticalCenter } text: chat.modelData.title; wrapMode: Text.NoWrap; elide: Text.ElideRight; font.pixelSize: 13; color: chat.on ? Theme.c.pickedInk : Theme.c.ink }
                    IconPush { id: bin; visible: over.hovered || activeFocus; anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } size: 30; iconSize: 14; icon: "trash-2"; ink: chat.on ? Theme.c.pickedInk : Theme.c.soft; hint: "Delete this chat"; onClicked: Past.remove_chat(chat.modelData.id) }
                }
            }
        }
        Push { id: more; anchors.bottom: parent.bottom; width: parent.width; small: true; icon: "history"; text: "All answers"; onClicked: Window.window.open("history") }
    }
}
