import QtQuick
import QtQuick.Effects
import Dash

// The small window above other apps. A pill while it listens, a card when there is an answer.
Window {
    id: root
    objectName: "overlay"
    transientParent: null                                // it opens although the main window never did
    readonly property bool thin: Prefs.v.overlay_opacity < 85       // quiet greys would not be readable any more
    readonly property QtObject pal: Theme.card
    readonly property string corner: Prefs.v.overlay_corner
    readonly property bool low: corner.startsWith("bottom")
    readonly property bool left: corner.endsWith("left")
    readonly property int edge: 22                       // room for the shadow
    property bool away: false                            // left out of its own screen picture
    property bool dismissed: false                       // hidden by the person
    property bool open: false                            // card rather than pill
    property bool help: false
    property bool chatting: false                        // the person reads the answers in the main window
    property string message: ""
    property string messageIcon: ""
    property bool spread: false                          // drawn as a card, kept while it fades away
    property bool sampling: false                        // shows an example while its settings change
    readonly property var turn: sampling ? { id: -2, question: "Why do we have leap years?", status: "done", provider: "Example", seconds: 0.9 } : Live.turn
    readonly property string status: turn?.status ?? ""
    readonly property bool pinned: Prefs.v.overlay_pinned
    readonly property bool wanted: sampling || !dismissed && (open || Live.on || message !== "")
    readonly property int stay: Math.max(Prefs.v.overlay_seconds * 1000, Math.min(120000, (turn?.text ?? "").length * 45))
    Binding { target: root; property: "spread"; value: root.open || root.sampling; when: root.wanted; delayed: true; restoreMode: Binding.RestoreNone }

    function sample() { if (open) return; sampling = true; example.restart() }
    function put_away() { sampling = false }
    Timer { id: example; interval: 6000; onTriggered: root.sampling = false }

    function tell(text, icon) { message = text; messageIcon = icon; quiet.restart() }
    function shortcut(name) {
        if (name === "hide") { if (wanted) dismissed = true; else { dismissed = false; if (Live.count) reveal(); else if (!Live.on) tell("No answer to show. Ask a question first.", "info") } }
        else if (name === "help") { help = !help; dismissed = false; open = help || open; if (help) fade.stop(); else hold() }
        else if (name === "pin") { Prefs.set("overlay.pinned", !pinned); tell(pinned ? "Answers now stay until you close them." : "Answers now close by themselves.", pinned ? "pin" : "pin-off") }
        else if (["back", "forward", "recall"].includes(name) && Live.count) reveal()
        else if (name === "clear") { open = false; tell(Words.fresh, "check") }
        else if (name === "listen" && Live.on) dismissed = false
    }
    function reveal() { help = false; dismissed = false; open = true; hold() }
    function hold() { fade.stop(); if (!pinned && !help && !hover.hovered && (status === "done" || status === "failed" || status === "stopped")) fade.restart() }

    onPinnedChanged: hold()
    Connections {
        target: Live
        // Hidden with the shortcut means hidden: only something the person asks for brings it back.
        function onAsked() { root.sampling = false; if (root.chatting && Live.turn?.source === "typed") return; if (!root.dismissed || Live.turn?.source !== "voice") root.reveal() }
        function onAnswered() { root.hold() }
        function onTurn_changed() { if (!Live.count) root.open = false }
    }
    Timer {
        id: fade
        interval: root.stay
        onTriggered: {
            root.open = false
            if (Prefs.v.overlay_told || !Prefs.v.hotkey_hide) return
            Prefs.set("overlay.told", true)
            root.tell(Desk.pretty(Prefs.v.hotkey_hide) + " brings the answer back", "info")
        }
    }
    Timer { id: quiet; interval: Math.max(3000, root.message.length * 90); onTriggered: root.message = "" }

    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
    color: "transparent"
    title: "Dash answers"
    visible: (wanted || body.opacity > 0.01) && !away

    // Place it. The window grows at once and shrinks after the card has settled.
    readonly property var display: Application.screens.find(s => s.name === (Prefs.v.overlay_screen === "mouse" ? near : Prefs.v.overlay_screen)) ?? Application.screens[0]
    property string near: ""                             // the screen the mouse was on when the window came
    onWantedChanged: if (wanted && Prefs.v.overlay_screen === "mouse") near = Desk.screen_of_mouse()
    readonly property real bound: display.height * Prefs.v.overlay_max_height / 100
    readonly property real want: body.goal
    property real room: 60
    onWantChanged: { if (want > room) room = want; settle.restart() }
    Timer { id: settle; interval: Theme.ms(420) + 10; onTriggered: root.room = root.want }
    width: Prefs.v.overlay_width + edge * 2
    height: room + edge * 2
    screen: display
    readonly property bool custom: corner === "custom"
    // A place chosen by hand is kept on a screen that is still there.
    readonly property var home: Application.screens.find(s => Prefs.v.overlay_x + width / 2 >= s.virtualX && Prefs.v.overlay_x + width / 2 < s.virtualX + s.width && Prefs.v.overlay_y + 40 >= s.virtualY && Prefs.v.overlay_y + 40 < s.virtualY + s.height) ?? display
    function within(value, from, size, mine) { return Math.max(from - edge, Math.min(value, from + size + edge - mine)) }
    property bool dragging: false
    property point held
    x: dragging ? held.x : custom ? within(Prefs.v.overlay_x, home.virtualX, home.width, width) : left ? display.virtualX + 12 - edge + 8 : display.virtualX + display.desktopAvailableWidth - width - 12 + edge - 8
    y: dragging ? held.y : custom ? within(Prefs.v.overlay_y, home.virtualY, home.height, height) : low ? display.virtualY + display.desktopAvailableHeight - height - 12 + edge - 8 : display.virtualY + 12 - edge + 8

    Item {
        id: body
        readonly property real pillWidth: Math.min(pill.implicitWidth + 30, root.width - root.edge * 2)
        // While an answer is written, the window stays one line ahead of the words.
        readonly property real ahead: root.status === "writing" && !root.help ? Math.round(Prefs.v.overlay_text_size * 1.7) : 0
        readonly property real goal: root.spread ? Math.min(root.bound, card.implicitHeight + ahead) : 44
        width: root.spread ? root.width - root.edge * 2 : pillWidth
        height: goal
        x: root.left ? root.edge : root.width - root.edge - width
        y: root.low ? root.height - root.edge - height : root.edge
        opacity: root.wanted ? 1 : 0
        scale: root.wanted ? 1 : 0.94
        transformOrigin: root.low ? (root.left ? Item.BottomLeft : Item.BottomRight) : (root.left ? Item.TopLeft : Item.TopRight)
        Behavior on width { enabled: Theme.motion; Spring { epsilon: 0.3 } }
        Behavior on height { enabled: Theme.motion; Spring { epsilon: 0.3 } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(170) } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } }
        onWidthChanged: place.restart()
        onHeightChanged: place.restart()
        // Clicks next to the pill belong to the app below it.
        Timer { id: place; interval: 60; onTriggered: Desk.shape(root, body.x - root.edge, body.y - root.edge, body.width + root.edge * 2, body.height + root.edge * 2) }

        RectangularShadow { anchors.fill: parent; offset.y: 10; blur: 30; spread: -6; radius: ground.radius; color: root.pal.shade }
        Pane {
            id: ground
            anchors.fill: parent
            radius: root.spread ? 20 : 22
            pal: root.pal
            color: Qt.alpha(root.pal.panel, Prefs.v.overlay_opacity / 100)
            Behavior on radius { NumberAnimation { duration: Theme.ms(200) } }
        }
        // A voice lifts the light at the lower edge. When an answer takes a while, a light goes round the card instead.
        VoiceGlow { anchors.fill: parent; corner: ground.radius; small: !root.spread; surface: root.pal.panel; on: Live.on && Live.state !== "starting" && !round.on; level: Live.level }
        Beam { id: round; corner: ground.radius; surface: root.pal.panel; on: root.spread && root.status === "thinking" && slow.past }
        Slow { id: slow; on: root.status === "thinking"; interval: 3000 }
        HoverHandler { id: hover; onHoveredChanged: root.hold() }
        DragHandler {
            target: null
            onActiveChanged: if (active) { root.held = Qt.point(root.x, root.y); root.dragging = true }
                             else { Prefs.set("overlay.x", Math.round(root.held.x)); Prefs.set("overlay.y", Math.round(root.held.y)); Prefs.set("overlay.corner", "custom"); root.dragging = false }
            onActiveTranslationChanged: if (active) root.held = Qt.point(root.held.x + centroid.scenePosition.x - centroid.scenePressPosition.x, root.held.y + centroid.scenePosition.y - centroid.scenePressPosition.y)
        }

        Item {
            // The pill widens a moment after its words change. What does not fit yet waits inside it.
            anchors { fill: parent; rightMargin: 13 }
            clip: true
        Row {
            id: pill
            x: 15; height: 44
            spacing: 11
            readonly property string words: root.message || (Live.waiting ? "Press Ask to answer" : Live.heard) || ({ starting: "Getting ready", hearing: "Hearing a voice" })[Live.state] || "Listening"
            opacity: root.spread ? 0 : 1
            readonly property bool here: Live.on || root.message !== "" || !root.wanted
            // Nothing to say while a card is opening by itself.
            visible: opacity > 0 && here
            // One of them speaks at a time: what was there leaves first, then the other comes.
            Behavior on opacity { SequentialAnimation { PauseAnimation { duration: root.spread ? 0 : Theme.ms(90) } NumberAnimation { duration: Theme.ms(root.spread ? 90 : 150) } } }
            Binding { target: said; property: "text"; value: pill.words; when: root.wanted; delayed: true; restoreMode: Binding.RestoreNone }
            Puff { visible: root.message === ""; anchors.verticalCenter: parent.verticalCenter; size: 28; looks: false; mode: Live.state === "starting" ? "thinking" : Live.on ? "listening" : "idle" }
            Icon { visible: root.message !== ""; name: root.messageIcon; size: 16; color: root.pal.warm; anchors.verticalCenter: parent.verticalCenter }
            Status {
                id: said
                anchors.verticalCenter: parent.verticalCenter
                busy: root.message === "" && Live.state === "starting"
                width: Math.min(implicitWidth, root.width - root.edge * 2 - 124)
                elide: Text.ElideRight; wrapMode: Text.NoWrap
                pal: root.pal; kind: "strong"; font.weight: Font.Medium; font.pixelSize: 13
            }
            Push { visible: Live.waiting && !root.message; small: true; kind: "warm"; text: "Ask"; next: true; pal: root.pal; height: 30; anchors.verticalCenter: parent.verticalCenter; onClicked: Live.ask_waiting() }
            IconPush { visible: Live.on && !root.message; chip: true; pal: root.pal; size: 30; iconSize: 12; icon: "square"; hint: "Stop listening"; anchors.verticalCenter: parent.verticalCenter; onClicked: Live.stop() }
        }
        }

        Item {
            id: card
            anchors.fill: parent
            implicitHeight: head.height + (root.help ? keys.implicitHeight + 28 : newer.height + Math.max(reply.implicitHeight, words.back ? 280 : 0) + 15)
            opacity: root.spread ? 1 : 0
            visible: opacity > 0
            clip: true
            Behavior on opacity { SequentialAnimation { PauseAnimation { duration: root.spread && pill.here ? Theme.ms(110) : 0 } NumberAnimation { duration: Theme.ms(root.spread ? 240 : 90) } } }

            Item {
                id: head
                readonly property bool tight: root.width - root.edge * 2 < 420
                width: parent.width; height: 58
                Puff { x: 14; anchors.verticalCenter: parent.verticalCenter; size: 32; looks: false; mode: root.help ? "idle" : ({ thinking: "thinking", writing: "answering", failed: "worried" })[root.status] ?? "idle" }
                Doing {
                    busy: !root.help && root.message === "" && (root.status === "thinking" || root.status === "writing")
                    doing: head.tight || root.status === "writing" ? "" : root.turn?.source === "screen" ? "searching" : "breathing"
                    x: 56; anchors.verticalCenter: parent.verticalCenter
                    pal: root.pal; color: root.thin ? root.pal.ink : root.pal.soft
                    widest: tools.x - x - 8
                    text: root.message || (root.help ? "Shortcuts" : ({ thinking: "Thinking", writing: "Answering", failed: "No answer", stopped: "Stopped",
                        done: (root.turn?.provider ?? "") + (root.turn?.cut ? ", length limit" : ", " + (root.turn?.seconds ?? 0) + " s") })[root.status] ?? "")
                }
                Row {
                    id: tools
                    anchors { right: parent.right; rightMargin: 13; verticalCenter: parent.verticalCenter }
                    spacing: head.tight ? 4 : 8
                    IconPush { visible: !root.help && Live.count > 1; chip: true; pal: root.pal; icon: "chevron-left"; hint: "Earlier answer"; enabled: Live.index > 0; onClicked: Live.move(-1) }
                    IconPush { visible: !root.help && Live.count > 1; chip: true; pal: root.pal; icon: "chevron-right"; hint: "Later answer"; enabled: Live.index < Live.count - 1; onClicked: Live.move(1) }
                    CopyPush { visible: !root.help && root.status === "done"; chip: true; pal: root.pal; value: root.turn?.text ?? "" }
                    IconPush { visible: root.status === "thinking" || root.status === "writing"; chip: true; pal: root.pal; iconSize: 13; icon: "square"; hint: "Stop this answer"; onClicked: Live.cancel() }
                    IconPush { chip: true; pal: root.pal; iconSize: 15; icon: "pin"; on: root.pinned; fill: root.pinned; hint: root.pinned ? "Unpin" : "Keep answers open"; onClicked: Prefs.set("overlay.pinned", !root.pinned) }
                    IconPush { chip: true; pal: root.pal; icon: "x"; hint: "Close"; onClicked: { root.help = false; root.open = false; root.sampling = false } }
                }
            }
            Item {
                // Dash heard another question and waits to be asked.
                id: newer
                visible: Live.waiting && !root.help && !root.sampling
                x: 18; y: head.height - 2; width: parent.width - 36; height: visible ? 48 : 0
                Txt { anchors { left: parent.left; right: go.left; rightMargin: 12; verticalCenter: parent.verticalCenter; verticalCenterOffset: -4 } pal: root.pal; kind: "strong"; font.pixelSize: 13; wrapMode: Text.NoWrap; elide: Text.ElideRight; text: Live.heard }
                Push { id: go; anchors { right: parent.right; verticalCenter: parent.verticalCenter; verticalCenterOffset: -4 } height: 36; small: true; kind: "warm"; text: "Ask"; next: true; pal: root.pal; onClicked: Live.ask_waiting() }
            }
            Flickable {
                id: words
                visible: !root.help
                anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: head.height - 2 + newer.height; bottom: parent.bottom; leftMargin: 18; rightMargin: 18; bottomMargin: 16 }
                clip: true
                // Earlier answers stand above this one. The window keeps the size of this one until somebody scrolls up to them.
                property bool back: false
                contentHeight: reply.y + Math.max(reply.implicitHeight, back ? 0 : height)
                property bool touched: false        // nobody scrolled yet: this answer stays at its first line
                readonly property bool byHand: moving || glide.running || rail.pulled
                function start() { if (!touched && contentY !== reply.y) contentY = reply.y }
                onByHandChanged: if (byHand) touched = true
                onContentYChanged: if (!byHand) start(); else if (reply.y > 0 && contentY < reply.y - 6) back = true
                boundsBehavior: Flickable.StopAtBounds
                readonly property real end: Math.max(0, contentHeight - height)
                WheelHandler {
                    acceptedDevices: PointerDevice.Mouse
                    onWheel: event => { glide.to = Math.max(0, Math.min(words.end, (glide.running ? glide.to : words.contentY) - event.angleDelta.y * 0.8)); glide.restart() }
                }
                NumberAnimation { id: glide; target: words; property: "contentY"; duration: Theme.ms(320); easing.type: Easing.OutCubic }
                readonly property int number: root.turn?.id ?? -1
                onNumberChanged: { glide.stop(); back = touched = false; start(); if (Theme.motion && root.spread) { turnOver.restart(); sure.restart() } }
                Timer { id: sure; interval: 340; onTriggered: turnOver.complete() }      // the words never wait for a busy computer
                // Another answer fades in while the window takes its new size.
                NumberAnimation { id: turnOver; target: reply; property: "opacity"; from: 0; to: 1; duration: 220; easing.type: Easing.OutQuad }
                Column {
                    id: earlier
                    property real before: 0
                    visible: !root.sampling
                    width: parent.width
                    onHeightChanged: { if (words.touched) words.contentY += height - before; before = height }      // what is being read stays where it is
                    Repeater {
                        model: ListModel {
                            id: kept
                            // Only what is new is drawn, so that a question never waits for old answers.
                            function match() {
                                const all = Live.kept
                                while (count && get(0).number !== all[0]) remove(0)
                                for (let n = 0; n < all.length; n++) if (n >= count) append({ number: all[n] }); else if (get(n).number !== all[n]) set(n, { number: all[n] })
                                if (count > all.length) remove(all.length, count - all.length)
                            }
                        }
                        Column {
                            id: old
                            required property int index
                            required property int number
                            readonly property var turn: { Live.kept; return visible ? Live.read(number) : null }
                            visible: index < Live.index
                            width: earlier.width; spacing: 8; bottomPadding: 16
                            Txt { width: parent.width; pal: root.pal; kind: "small"; color: root.thin ? root.pal.ink : root.pal.faint; maximumLineCount: 2; elide: Text.ElideRight; text: old.turn?.title ?? "" }
                            Answer { width: parent.width; pieces: old.turn?.pieces ?? []; pal: root.pal; size: Prefs.v.overlay_text_size }
                            Item { width: 1; height: 4 }
                            Rectangle { width: parent.width; height: 1; color: root.pal.line }
                        }
                    }
                    Component.onCompleted: kept.match()
                    Connections { target: Live; function onKept_changed() { kept.match() } }
                }
                Column {
                    id: reply
                    y: earlier.visible ? earlier.height : 0
                    onYChanged: words.start()
                    width: parent.width
                    spacing: 10
                    Txt { id: ask; visible: text !== ""; width: parent.width; pal: root.pal; kind: "small"; color: root.thin ? root.pal.ink : root.pal.faint; maximumLineCount: 2; elide: Text.ElideRight; text: root.turn?.title ?? "" }
                    Answer { width: parent.width; pieces: root.sampling ? [{ code: false, text: "A year is about six hours longer than 365 days. Every fourth year gets one more day, so the seasons stay in the same months." }] : Live.pieces; pal: root.pal; size: Prefs.v.overlay_text_size }
                    Source { visible: !root.sampling && root.status === "done" && file !== ""; file: root.turn?.notes ?? ""; widest: parent.width; pal: root.pal; ink: root.thin ? root.pal.ink : root.pal.soft }
                    Txt { visible: !!root.turn?.fell_back; width: parent.width; pal: root.pal; kind: "small"; text: (root.turn?.fell_back ?? "") + " did not answer, so Dash asked the next one." }
                    Txt { visible: !!root.turn?.unsaved; width: parent.width; pal: root.pal; kind: "small"; text: Words.unsaved }
                    Txt { visible: !!root.turn?.unread; width: parent.width; pal: root.pal; kind: "small"; text: Words.unread }
                    Txt { visible: !!(root.turn?.saw || root.turn?.unseen); width: parent.width; pal: root.pal; kind: "small"; text: root.turn?.saw ? Words.saw : Words.unseen }
                    Column {
                        visible: root.status === "failed"
                        width: parent.width
                        spacing: 4
                        Txt { width: parent.width; pal: root.pal; kind: "strong"; text: root.turn?.problem?.title ?? "" }
                        Txt { width: parent.width; pal: root.pal; kind: "small"; color: root.pal.soft; text: root.turn?.problem?.fix ?? "" }
                        Item { width: 1; height: 4 }
                        Row {
                            spacing: 6
                            id: ways
                            readonly property string trouble: root.turn?.problem?.kind ?? ""
                            readonly property bool locked: ["bad_key", "no_key", "no_model"].includes(trouble)
                            Push { visible: !ways.locked; pal: root.pal; small: true; text: "Ask again"; icon: "refresh-cw"; onClicked: Live.again() }
                            Push { visible: ways.trouble !== "offline"; pal: root.pal; small: true; kind: ways.locked ? "plain" : "ghost"; text: ({ bad_key: "Check the key", no_key: "Add a key", no_model: "Choose a model" })[ways.trouble] ?? "Switch provider"; next: true; onClicked: Desk.wanted("settings.accounts") }
                        }
                    }
                }
            }
            Rail {
                id: rail
                of: words; gliding: glide.running; pal: root.pal
                visible: words.visible && words.end > 2
                x: parent.width - 11
                y: words.y + (words.height - height) * Math.min(1, words.contentY / Math.max(1, words.end))
                onHeld: glide.stop()
            }
            ShortcutList { id: keys; visible: root.help; x: 18; y: head.height; width: parent.width - 36; pal: root.pal; short_: true }
        }
    }
}
