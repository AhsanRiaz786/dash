import QtQuick
import Dash

// At rest: a greeting, the question box and what the person may want next. While Dash listens or answers,
// the box moves to the bottom, the conversation takes the middle and the stage stands on top.
Item {
    id: page
    readonly property real wide: Math.min(width - 72, width > 1120 ? 920 : 760)      // the same left edge as every other page
    readonly property real edge: Math.max(36, (width - wide) / 2)
    readonly property var turn: Live.turn?.id > -1000 ? Live.turn : null      // not one that was opened again in Ask
    readonly property bool canListen: Accounts.stt_cloud ? Accounts.stt_ready : Models.ready
    readonly property var headline: ({ off: canListen ? "Ready when you are" : Accounts.stt_cloud ? "Add a speech key first" : Models.busy ? "Almost ready" : Models.paused ? (talking ? "Paused" : "Download paused") : "One download first", starting: "Getting ready", listening: "Listening", hearing: "Hearing a voice" })
    // While an answer is made, that is the news. A new voice still comes first.
    readonly property bool working: busy && (Live.state === "off" || Live.state === "listening")
    readonly property string now: working ? (turn.status === "thinking" ? "Thinking" : "Answering") : headline[Live.state]
    readonly property string under: working ? (Live.on ? "Dash goes on listening meanwhile." : "The answer appears below.") : Live.heard || (Live.on && Live.away ? "Reaching " + Accounts.stt_label + " again. What is said is kept." : Live.on ? hushed ? "The answer window stays hidden until you press " + Desk.pretty(Prefs.v.hotkey_hide) + "." : Live.state === "starting" ? (Accounts.stt_cloud ? "Connecting to " + Accounts.stt_label : "Loading the speech files") : "Waiting for a question." + (talking ? "" : " The answer opens at the edge of your screen.")
        : Accounts.stt_cloud && !Accounts.stt_ready ? (Prefs.v.stt_provider === "other" ? "Your speech server needs an address." : "Dash needs your " + Accounts.stt_label + " key once.")
        : !Accounts.stt_cloud && Models.busy && !Models.ready ? Models.detail + (talking ? " downloaded" : " of the speech files are here. You can type a question meanwhile.")
        : !Accounts.stt_cloud && Models.paused ? Models.detail + (talking ? " downloaded" : " of the speech files are here. Carry on when it suits you.")
        : !Accounts.stt_cloud && !Models.ready ? "Dash needs its speech files once: " + Models.detail + ". After that, speech becomes text on this computer."
        : (Prefs.v.audio_source === "system" ? "Dash hears calls and videos on this computer. " : "Dash hears your microphone. ") + (talking ? "" : "In a real interview, only if they agree."))
    readonly property bool hushed: Window.window?.answers.dismissed ?? false
    readonly property bool small: height < 640
    // While the page opens it has no size yet. The stage takes its height at once and moves only after that.
    property bool settled: false
    function settle() { settled = true }
    onHeightChanged: if (height > 0 && !settled) Qt.callLater(page.settle)
    readonly property bool taken: Desk.failed.includes("listen")
    readonly property bool busy: turn?.status === "thinking" || turn?.status === "writing"
    readonly property bool talking: !!turn         // the answer matters more than the ring now
    readonly property var way: Live.problem && Live.problem.kind !== "no_models" && (Accounts.ready || Live.problem.kind !== "no_key") ? Live.problem : null
    // Two warnings at a time are enough, the most urgent first. More would push the question box out of a small window.
    readonly property var warned: [wayCard, savingCard, lostCard, silenceCard, movedCard, keyCard, filesCard].filter(one => one.problem).slice(0, 2)
    readonly property bool live: Live.state !== "off"
    readonly property bool calm: !live && !talking
    // 0 is the page at rest, 1 the page at work. Everything between the two follows from it.
    property real sit: calm ? 0 : 1
    Behavior on sit { enabled: Theme.motion && page.settled; NumberAnimation { duration: 460; easing { type: Easing.BezierSpline; bezierCurve: [0.2, 0, 0, 1, 1, 1] } } }
    function between(rest, work) { return rest + (work - rest) * sit }
    function go(idea) {
        if (idea.kind === "files") { if (!Models.busy) Models.start() }
        else if (idea.kind === "chat") { if (Live.carry_on(Number(idea.where))) Window.window.open("ask"); else Window.window.say("Your history is busy. Try again in a moment.", "triangle-alert") }
        else if (idea.kind === "region") { Next.did("region"); Desk.pick_area() }
        else if (idea.kind === "text") Window.window.say(Prefs.v.hotkey_text ? "Select text in any app, then press " + Desk.pretty(Prefs.v.hotkey_text) + "." : "Choose keys for it first.", "mouse-pointer-2", Prefs.v.hotkey_text ? "" : "Shortcuts", () => Window.window.open("settings.shortcuts"))
        else if (idea.kind === "notes") consent.agree(() => { if (!Live.on) Live.toggle() })
        else Window.window.open(idea.where)
    }
    NotesSwitch { id: consent; visible: false }
    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }
    Connections { target: Live; function onAsked() { Qt.callLater(() => { const last = lines.last(); if (last) talk.reveal(last) }) } function onDraft_sent() { type.text = "" } }
    readonly property bool stays: true
    function arrived() {
        // The first words somebody types belong here.
        type.put(Live.draft)
        Qt.callLater(() => { page.Window.window?.rest(type.input); if (talking) talk.contentY = talk.end })
    }

    Scroll {
        id: talk
        anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: page.talking && page.live ? 30 + hero.height + 4 : 0; bottom: dock.top; bottomMargin: 10 }
        opacity: Math.max(0, page.sit * 2 - 1); visible: opacity > 0
        edge: page.edge; lead: page.talking ? 18 : 30
        under: more.visible ? more.height + 40 : 24
        rightward: page.width - page.edge - page.wide
        Item { visible: !page.talking; width: parent.width; height: hero.height }
        Panel {
            visible: page.canListen && !page.talking
            width: parent.width; pad: 0; implicitHeight: 64
            SettingRow { x: 20; width: parent.width - 40; height: 64; last: true; title: Notes.taking ? "Taking notes, " + Notes.lasted : "Take notes"; note: Notes.taking ? "Your tasks and the decisions are ready when you stop." : "Get your tasks and the decisions after the meeting."; NotesSwitch {} }
        }
        Panel {
            // What the person promised in earlier meetings, just before the next one.
            id: due
            readonly property int most: 2
            visible: Notes.mine.length > 0 && !page.turn && !page.talking
            width: parent.width; pad: 20
            Column {
                width: parent.width
                Item {
                    width: parent.width; height: 34
                    Row { spacing: 10; Chip { name: "list-checks" } Txt { text: "Still to do"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } Tag { text: Notes.mine.length; anchors.verticalCenter: parent.verticalCenter } }
                    Push { visible: Notes.mine.length > due.most; anchors.right: parent.right; small: true; kind: "ghost"; next: true; text: "All"; onClicked: Window.window.open("meetings") }
                }
                Repeater {
                    model: Notes.mine.slice(0, due.most)
                    NoteLine { required property var modelData; required property int index; task: true; entry: modelData; from: modelData.from; last: index === Math.min(due.most, Notes.mine.length) - 1; onTicked: done => Notes.done(modelData.id, modelData.at, done) }
                }
            }
        }
        FirstTime { id: guide; width: parent.width; visible: wanted }
        Talk { id: lines; awake: page.visible; visible: page.talking; width: parent.width; onAbout: Desk.wanted("profile") }
        Flow {
            id: more
            visible: page.talking && !page.busy
            x: 42; width: parent.width - 42; spacing: 8
            Repeater {
                model: page.turn?.status === "done" ? Live.ready_made : []
                Pill { required property string modelData; text: modelData; icon: "chevron-right"; onClicked: Live.refine(modelData) }
            }
            Pill { text: "New topic"; icon: "plus"; onClicked: { Live.clear(); type.input.forceActiveFocus(); Window.window.say(Words.fresh, "check") } }
        }
    }
    Rise {
        // On the start page it scrolls along. Over a conversation it stays.
        id: stage
        opacity: page.live ? Math.max(0, page.sit * 2 - 1) : 0; visible: opacity > 0
        Behavior on opacity { enabled: !page.live && Theme.motion; NumberAnimation { duration: 180 } }
        z: 1; x: page.edge; y: 30 - (page.talking ? 0 : talk.contentY); width: page.wide
        Rectangle {
            // The stage. Ring, words and button stand together as one group. While Dash answers it becomes a slim bar.
            id: hero
            width: parent.width; height: page.talking ? 116 : page.small ? 236 : 296
            Behavior on height { enabled: Theme.motion && page.settled; NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
            radius: Theme.c.plump ? 32 : 20
            color: Theme.c.hero
            border { width: 1; color: Theme.c.heroLine }
            clip: true
            TopLight { light: Theme.c.plump ? Qt.alpha(Theme.deep.topLight, 0.45) : Theme.deep.topLight; corner: hero.radius }
            property real shift: page.talking ? 1 : 0      // 0 is the large stage, 1 the slim bar
            Behavior on shift { enabled: Theme.motion; NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
            function between(large, slim) { return large + (slim - large) * shift }
            readonly property real wide: Math.min(page.small ? 216 : 276, width * 0.42)      // the ring of the large stage
            readonly property real words: Math.min(400, width - wide - 24 - 52)
            readonly property real start: (width - wide - 24 - words) / 2
            Crowd {
                anchors.fill: parent; visible: opacity > 0
                opacity: 1 - hero.shift
                big: page.small ? 0.8 : 1
                aside: Math.max(0, 66 * big - (hero.width - hero.wide - 24 - hero.words) / 2)
                drawn: Live.on || page.talking
                middle: Qt.point(ring.x + ring.width / 2, ring.y + ring.height / 2)
                onSwallowed: puff.hop()
            }
            Garland { x: hero.radius; width: parent.width - x * 2; opacity: 1 - hero.shift; level: Live.level; on: Live.on }
            VoiceRing {
                id: ring
                side: hero.between(hero.wide, 124)
                x: hero.between(hero.start + hero.wide / 2, 89) - side / 2; y: hero.between(hero.height / 2, 58) - side / 2
                mode: Live.state === "off" ? "idle" : Live.state === "starting" || page.turn?.status === "thinking" ? "processing" : "listening"
                level: Live.level
            }
            Puff {
                id: puff
                // Dash itself sits inside its ring.
                size: page.small ? 84 : 108
                scale: hero.between(1, 38 / size)
                transformOrigin: Item.Center
                x: ring.x + ring.width / 2 - size / 2 - 0.086 * size * scale
                y: ring.y + ring.height / 2 - size / 2 - 0.012 * size
                level: Live.level
                mode: page.way ? "worried" : page.turn?.status === "thinking" || Live.state === "starting" ? "thinking" : page.turn?.status === "writing" ? "answering" : Live.on ? "listening" : "idle"
            }
            Column {
                id: told
                x: hero.between(hero.start + hero.wide + 24, 178)
                y: hero.between((hero.height - height - 20 - act.height) / 2, (116 - height) / 2)
                width: hero.between(hero.words, hero.width - 178 - act.width - 46)
                // The words let go while the stage changes shape, so the line never runs through them.
                opacity: Math.max(0, hero.shift < 0.5 ? 1 - hero.shift * 3.4 : hero.shift * 5 - 4)
                spacing: 5
                Txt { width: parent.width; text: page.now; kind: "title"; wrapMode: Text.NoWrap; elide: Text.ElideRight; font.pixelSize: hero.shift > 0.5 ? 24 : page.small ? 27 : 32; color: Theme.c.heroInk }
                Txt {
                    width: parent.width; maximumLineCount: 2; elide: Text.ElideRight
                    color: Theme.c.heroSoft; font.pixelSize: hero.shift > 0.5 ? 14 : 15
                    text: page.under
                    // Room for two lines, so the heading keeps its place when the words change.
                    height: implicitHeight + Math.max(0, two.implicitHeight - implicitHeight) * (1 - hero.shift)
                    Txt { id: two; visible: false; text: "1\n2"; font.pixelSize: 15 }
                }
            }
            Row {
                id: act
                x: hero.between(told.x, hero.width - 26 - width); y: hero.between(told.y + told.height + 20, (116 - height) / 2)
                spacing: 12
                Push {
                    visible: !loading.visible
                    pal: Theme.deep; kind: Live.on ? "plain" : "warm"
                    text: Live.state === "starting" ? "Cancel" : Live.on ? "Stop listening" : page.canListen ? "Start listening" : Accounts.stt_cloud ? "Set up speech" : "Download, " + Models.detail
                    icon: Live.state === "starting" ? "x" : Live.on ? "square" : page.canListen ? "play" : Accounts.stt_cloud ? "key-round" : "download"
                    onClicked: if (Live.on || page.canListen) Live.toggle(); else if (Accounts.stt_cloud) Window.window.open("settings.listening"); else Models.start()
                }
                Fetching { id: loading; visible: !Accounts.stt_cloud && (Models.busy || Models.paused) && !Live.on; pal: Theme.deep; small: false; strong: true }
                Chord { visible: !page.talking && page.canListen && !page.taken; anchors.verticalCenter: parent.verticalCenter; chord: Prefs.v.hotkey_listen; pal: Theme.deep }
                Push { visible: !page.talking && page.canListen && page.taken; anchors.verticalCenter: parent.verticalCenter; small: true; kind: "ghost"; next: true; pal: Theme.deep; text: Desk.pretty(Prefs.v.hotkey_listen) + " is taken"; onClicked: Window.window.open("settings.shortcuts") }
            }
            Progress { visible: !Accounts.stt_cloud && (Models.busy || Models.paused) && !Models.ready; anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 26; rightMargin: 26; bottomMargin: 10 } value: Models.progress; ink: Models.busy ? Theme.deep.warm : Theme.c.heroSoft; track: Theme.c.heroLine }
        }
    }
    Column {
        // The greeting. Dash sits in its ring above it, when there is room.
        id: hello
        readonly property bool roomy: page.height - dock.height - next.height - 130 > 150
        readonly property real begin: Math.max(20, (page.height - height - dock.height - next.height - 40) / 2 - 8)
        x: dock.x; width: dock.width; y: begin - 40 * page.sit; spacing: 10
        opacity: Math.max(0, 1 - page.sit * 2.4); visible: opacity > 0
        Rise {
            visible: hello.roomy; width: parent.width; height: 136
            VoiceRing { id: orbit; side: 148; anchors.horizontalCenter: parent.horizontalCenter; y: -6; mode: "idle" }
            Puff { size: 62; x: orbit.x + 74 - size * 0.586; y: orbit.y + 74 - size * 0.512; mode: page.way ? "worried" : "idle" }
        }
        Rise { width: parent.width; order: 1; Txt { width: hello.width; horizontalAlignment: Text.AlignHCenter; text: Next.greeting; kind: "title"; font.pixelSize: page.small ? 28 : 34; wrapMode: Text.NoWrap; elide: Text.ElideRight } }
    }
    Column {
        id: next
        property var ideas: []
        readonly property string sign: JSON.stringify(Next.ideas)
        onSignChanged: ideas = Next.ideas
        x: dock.x; width: dock.width; y: dock.y + dock.height + 14
        height: 138       // room for three, so nothing jumps when one goes
        // Warnings push these down. In a small window only those show that still fit as a whole.
        readonly property int fits: Math.floor((page.height - 8 - (hello.begin + hello.height + 38 + dock.height)) / 46)
        opacity: Math.max(0, 1 - page.sit * 2.4); visible: opacity > 0
        Repeater {
            model: next.ideas
            Rise {
                required property var modelData
                required property int index
                visible: index < next.fits
                width: next.width; order: index + 3; rise: 14
                IdeaRow {
                    width: next.width; idea: modelData; note: modelData.kind === "files" ? Models.detail : modelData.note
                    onChosen: page.go(modelData)
                    onSent: Next.send_away(modelData.id)
                    Fetching { visible: modelData.kind === "files" && (Models.busy || Models.paused) }
                }
            }
        }
    }
    Column {
        // What needs an answer stands right above the box, wherever the conversation is scrolled to.
        id: dock
        width: page.between(Math.min(page.wide, 720), page.wide); x: page.edge + (page.wide - width) / 2; spacing: 12
        y: page.between(hello.begin + hello.height + 24, page.height - 24 - height)
        Panel {
            // Answering by itself is off, so the question waits for a press.
            visible: Live.waiting
            width: parent.width; pad: 14
            Item {
                width: parent.width; height: Math.max(40, heard.height)
                Column { id: heard; x: 6; anchors.verticalCenter: parent.verticalCenter; width: parent.width - reply.width - 24; spacing: 1; Txt { text: "Dash heard a question"; kind: "small" } Txt { width: parent.width; text: Live.heard; kind: "strong"; maximumLineCount: 2; elide: Text.ElideRight } }
                Push { id: reply; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: "Answer it"; kind: "main"; next: true; onClicked: Live.ask_waiting() }
            }
        }
        Notice { id: lostCard; visible: page.warned.includes(lostCard)
            width: parent.width; warm: true; closable: true; onClosed: Desk.forgive()
            problem: Desk.damaged.length ? { title: "Dash could not read its " + Desk.damaged.join(" and "), fix: "It started with new ones. The old file is kept in the data folder.", kind: "document" } : null
            action: "Open the folder"; onActed: Desk.open("data")
        }
        Notice { id: savingCard; visible: page.warned.includes(savingCard)
            width: parent.width; warm: true
            problem: Desk.read_only ? { title: "Dash can't save anything right now", fix: "Its history file is read-only, or another program is using it. Dash keeps trying. Until then, new answers and documents last only while Dash is open.", kind: "document" } : null
            action: "Open the folder"; onActed: Desk.open("data")
        }
        Notice { id: wayCard; visible: page.warned.includes(wayCard); width: parent.width; problem: page.way; closable: true; onClosed: Live.dismiss(); action: "Check the sound"; onActed: Window.window.open("settings.listening") }
        Notice { id: movedCard; visible: page.warned.includes(movedCard)
            width: parent.width; warm: true; closable: true; onClosed: Live.forget_switch()
            problem: Live.switched && Live.on ? { title: "This computer listens now", fix: Live.switched + " Nothing was lost.", kind: "offline" } : null
            action: "Speech settings"; onActed: Window.window.open("settings.listening")
        }
        Notice { id: silenceCard; visible: page.warned.includes(silenceCard)
            width: parent.width; warm: true
            problem: Live.silent && Live.on ? { title: "No sound has reached Dash yet", fix: Prefs.v.audio_source === "system" ? "Play something on this computer. If the line stays flat, check where Dash listens." : "Say something. If the line stays flat, check which microphone Dash uses.", kind: "silent" } : null
            action: "Check the sound"; onActed: { Live.stop(); Window.window.open("settings.listening") }
        }
        Notice { id: keyCard; visible: page.warned.includes(keyCard)
            width: parent.width; warm: true
            problem: Accounts.ready ? null : Prefs.v.provider === "ollama" ? { title: "Dash has not reached Ollama yet", fix: "Open Ollama, then check the connection once.", kind: "offline" } : { title: "Choose who answers", fix: "Add a key from Groq or Google. It is free and takes about two minutes.", kind: "no_key" }
            action: Prefs.v.provider === "ollama" ? "Check it" : "Add a key"; onActed: Window.window.open("settings.accounts")
        }
        Notice { id: filesCard; visible: page.warned.includes(filesCard)
            width: parent.width; warm: true
            problem: Accounts.stt_cloud || Models.ready || Models.busy ? null : Models.problem
            action: "Carry on"; onActed: Models.start()
        }
        Rise {
            width: parent.width; order: 1
            Composer {
                id: type
                width: parent.width
                placeholder: page.turn ? Live.scope.kind === "meeting" ? "Ask about this meeting" : "Ask a follow-up question" : page.live ? "Or type a question" : "Ask anything"
                working: page.busy
                light: page.turn?.status === "thinking" && page.turn.source === "typed"
                tools: [PlusMenu {}, Pill { visible: Live.secret; chosen: true; icon: "x"; hint: "End this chat"; text: "Not saved"; onClicked: Live.hide(false) }]
                aside: Switcher {}
                note: Live.queued ? "Goes out after this answer" : ""
                onQueued: Live.ask_next(text)
                onTextChanged: Live.write(text)
                onSent: page.send()
                onStopped: Live.cancel()
            }
        }
    }
}
