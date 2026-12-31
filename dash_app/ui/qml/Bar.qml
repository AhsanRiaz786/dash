import QtQuick
import QtQuick.Effects
import Dash

// Dash as one line in front of other apps: a place to type, its tools below and two ways to use it under that.
// Answers open on the side of the bar that has more room. The window itself stands still, only what is in it moves.
Window {
    id: root
    objectName: "bar"
    required property var home            // the large window, which does what needs room
    property var answers: null           // the answer window, which stays quiet meanwhile
    property bool on: false              // it takes the place of the large window
    property bool hushed: false          // put away with a key, and back with the same one
    property string mode: "chat"
    property bool spread: false          // the conversation shows
    readonly property bool there: on && !hushed
    readonly property bool talking: lines.count > 0
    readonly property bool busy: ["thinking", "writing"].includes(Live.turn?.status ?? "")
    readonly property bool canListen: Accounts.stt_cloud ? Accounts.stt_ready : Models.ready

    // What the parts ask of the window they are in.
    readonly property string page: "bar"
    readonly property bool menuless: true
    readonly property bool welcome: false
    property bool keyboard: false
    property bool switching: false
    property real lastPress: 0
    function put(item) { const was = keyboard; item.forceActiveFocus(); keyboard = was }
    function rest(item) { put(item) }
    function hush(topic) {}
    function say(text, icon) { answers.tell(text, icon) }
    function open(name) { if (name === "switch" && Accounts.ready) switching = true; else { grow(); home.open(name) } }
    function ask(title, note, action, then, icon, keep, gentle) { grow(); home.ask(title, note, action, then, icon, keep, gentle) }
    onActiveFocusItemChanged: if (Date.now() - lastPress > 180) keyboard = true

    function begin() {
        spread = Live.count > 0 && ["ask", "session"].includes(home.page)
        mode = Live.on ? "live" : "chat"
        place(); hushed = false; on = true
        type.put(Live.draft)
        focus_()
    }
    function focus_() { raise(); requestActivate(); if (mode === "chat") put(type.input) }
    /** Back to the large window, on the conversation that was here. */
    function grow() {
        if (!on) return
        on = false
        if (!["ask", "session"].includes(home.page)) home.page = Live.on ? "session" : "ask"
        home.come()
    }
    function hide_() {
        hushed = true
        if (!Prefs.v.bar_told && Prefs.v.hotkey_bar) { Prefs.set("bar.told", true); answers.tell(Desk.pretty(Prefs.v.hotkey_bar) + " brings the bar back", "info") }
    }
    /** The key that works in every app: the bar comes, and goes again. */
    function shortcut() { if (there && active) hide_(); else if (on) { hushed = false; focus_() } else home.shrink() }
    function send() { if (type.text.trim()) { Live.ask(type.text); type.text = "" } }

    Connections {
        target: Live
        enabled: root.on
        function onAsked() { root.spread = true; Qt.callLater(() => { const last = lines.last(); if (last) talk.reveal(last) }) }
        function onDraft_sent() { type.text = "" }
        function onState_changed() { if (Live.on) root.mode = "live" }
    }
    Connections { target: Updates; function onChanged() { if (Updates.must && !Live.on) root.grow() } }

    transientParent: null
    title: "Dash"
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint
    color: "transparent"
    width: 680; height: Math.min(690, room.height)
    visible: (there || group.opacity > 0.01) && !(answers?.away ?? false)
    onVisibleChanged: if (visible) { Desk.guard(root); cut.restart() }
    onClosing: close => { close.accepted = false; hide_() }
    Shortcut { sequence: "Ctrl+J"; onActivated: root.grow() }
    Shortcut { sequence: "Ctrl+N"; onActivated: { Live.clear(); root.spread = false; root.put(type.input) } }
    Shortcut { sequence: "Escape"; onActivated: if (root.busy) Live.cancel(); else if (root.spread && root.talking) root.spread = false; else root.hide_() }

    // Where it stands: how far along and down the room of its screen.
    readonly property int edge: 26                      // for the shadow and the badge
    readonly property int wide: 600
    readonly property int tall: 104 + 10 + 42           // the bar at rest, with the two ways below it
    readonly property var display: Application.screens.find(s => s.name === Prefs.v.bar_screen) ?? Application.screens[0]
    readonly property rect room: { display.desktopAvailableWidth; display.desktopAvailableHeight; display.virtualX; display.virtualY; return Desk.room(display.name) }
    readonly property point rest_: Qt.point(room.x + 16 + Prefs.v.bar_x * Math.max(0, room.width - 32 - wide), room.y + 16 + Prefs.v.bar_y * Math.max(0, room.height - 32 - tall))
    property bool up: true                              // the answers open above
    property bool dragged: false
    property point held
    readonly property point spot: dragged ? held : rest_
    function place() { up = rest_.y + tall / 2 > room.y + room.height / 2 }
    screen: display
    x: Math.round(spot.x - (width - wide) / 2)
    y: Math.round(up ? spot.y + tall + edge - height : spot.y - edge)
    readonly property real free: (up ? rest_.y - room.y : room.y + room.height - rest_.y - tall) - 24
    function let_go() {
        const mid = Qt.point(held.x + wide / 2, held.y + tall / 2)
        const s = Application.screens.find(s => mid.x >= s.virtualX && mid.x < s.virtualX + s.width && mid.y >= s.virtualY && mid.y < s.virtualY + s.height) ?? display
        const now = Desk.room(s.name), part = (at, size) => size > 0 ? Math.max(0, Math.min(1, at / size)) : 0
        Prefs.set("bar.screen", s.name)
        Prefs.set("bar.x", part(held.x - now.x - 16, now.width - 32 - wide)); Prefs.set("bar.y", part(held.y - now.y - 16, now.height - 32 - tall))
        dragged = false
        place()
    }

    // Clicks beside it reach the app below. While a menu is open or something moves, the whole window is there.
    readonly property bool whole: plus.opened || who.opened || scope.opened || card.shown && card.opacity < 1
    onWholeChanged: if (whole) shape_(); else cut.restart()
    onUpChanged: cut.restart()
    Timer { id: cut; interval: Theme.ms(420) + 20; onTriggered: root.shape_() }
    function shape_() {
        if (!visible) return
        const low = group.y + group.height + edge, top = card.shown ? Math.min(card.y, group.y) : group.y, end = card.shown ? Math.max(card.y + card.height + edge, low) : low
        if (whole) Desk.shape(root, 0, 0, width, height); else Desk.shape(root, 0, Math.max(0, top - edge), width, end - Math.max(0, top - edge))
    }

    PointHandler { target: null; parent: root.contentItem; acceptedButtons: Qt.AllButtons; onActiveChanged: if (active) { root.lastPress = Date.now(); root.keyboard = false } }
    component Ground: Item {
        // The surface: see-through, with a thin rim and one low shadow.
        id: ground
        property real radius: 26
        RectangularShadow { anchors.fill: parent; offset.y: 8; blur: 24; spread: -4; radius: ground.radius; color: Theme.c.shade }
        Rectangle { anchors.fill: parent; radius: ground.radius; color: Qt.alpha(Theme.c.raised, Theme.c.glass ? 1 : 0.94); border { width: 1; color: Theme.c.ring } }
        Glass { radius: ground.radius; color: Theme.c.raised; much: 0.8 }
    }

    Item {
        id: group
        x: (root.width - root.wide) / 2; width: root.wide
        height: box.height + 10 + modes.height
        y: root.up ? root.height - root.edge - height : root.edge
        opacity: root.there ? 1 : 0
        scale: root.there ? 1 : 0.92
        transformOrigin: root.up ? Item.Bottom : Item.Top
        Behavior on opacity { NumberAnimation { duration: Theme.ms(170) } }
        Behavior on scale { enabled: Theme.motion; NumberAnimation { duration: 380; easing { type: Easing.BezierSpline; bezierCurve: [0.27, 1.06, 0.18, 1, 1, 1] } } }
        onHeightChanged: cut.restart()

        Item {
            id: box
            width: parent.width; height: root.mode === "chat" ? type.height : 104
            Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
            Ground { anchors.fill: parent }
            DragHandler {
                target: null
                onActiveChanged: if (active) { root.held = root.rest_; root.dragged = true } else root.let_go()
                onActiveTranslationChanged: if (active) root.held = Qt.point(root.held.x + centroid.scenePosition.x - centroid.scenePressPosition.x, root.held.y + centroid.scenePosition.y - centroid.scenePressPosition.y)
            }
            Composer {
                id: type
                width: parent.width; radius: 26; bare: true; keep: 34
                visible: opacity > 0; enabled: root.mode === "chat"
                opacity: root.mode === "chat" ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
                placeholder: scope.one ? "Ask about this meeting" : ({ meetings: "Ask about your meetings", documents: "Ask about your documents" })[Live.scope.kind] ?? (root.talking ? "Ask a follow-up question" : "Ask anything")
                working: root.busy
                light: Live.turn?.status === "thinking"
                tools: [
                    PlusMenu { id: plus; below: !root.up },
                    Scope { id: scope; below: !root.up },
                    IconPush { visible: Live.secret; chip: true; on: true; icon: "eye-off"; hint: "Not saved. Press to end this chat"; onClicked: Live.hide(false) },
                    Pill { visible: !Live.secret; icon: "crop"; text: "Screen"; hint: "Ask about part of the screen"; onClicked: plus.take("region") }
                ]
                aside: Switcher { id: who; tight: true; below: !root.up }
                onQueued: Live.ask_next(text)
                onTextChanged: Live.write(text)
                onSent: root.send()
                onStopped: Live.cancel()
            }
            Item {
                // The other way: Dash listens, and answers what is asked in the call.
                anchors.fill: parent
                visible: opacity > 0; enabled: root.mode === "live"
                opacity: root.mode === "live" ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
                VoiceGlow { anchors.fill: parent; corner: 26; small: true; surface: Theme.c.raised; on: Live.on && Live.state !== "starting"; level: Live.level }
                Puff { id: ear; x: 28; size: 50; anchors.verticalCenter: parent.verticalCenter; looks: false; level: Live.level; mode: Live.state === "starting" ? "thinking" : Live.on ? "listening" : "idle" }
                Column {
                    anchors { left: ear.right; leftMargin: 18; right: start.left; rightMargin: 16; verticalCenter: parent.verticalCenter } spacing: 2
                    Txt { width: parent.width; kind: "heading"; wrapMode: Text.NoWrap; elide: Text.ElideRight; text: ({ starting: "Getting ready", listening: "Listening", hearing: "Hearing a voice" })[Live.state] ?? (root.canListen ? "Ready when you are" : "Speech needs to be set up") }
                    Txt { width: parent.width; color: Theme.c.soft; maximumLineCount: 2; elide: Text.ElideRight; text: Live.heard || (Notes.taking ? "Taking notes, " + Notes.lasted : Prefs.v.audio_source === "system" ? "Hears calls and videos on this computer." : "Hears your microphone.") }
                }
                Push {
                    id: start
                    anchors { right: parent.right; rightMargin: 58; verticalCenter: parent.verticalCenter }
                    kind: Live.on ? "plain" : "main"; icon: Live.on ? "square" : "play"
                    text: Live.waiting ? "Answer it" : Live.on ? "Stop" : root.canListen ? "Start" : "Set up"
                    onClicked: if (Live.waiting) Live.ask_waiting(); else if (Live.on || root.canListen) Live.toggle(); else root.open("settings.listening")
                }
            }
            IconPush { anchors { right: parent.right; rightMargin: 13; top: parent.top; topMargin: 9 } size: 34; iconSize: 17; above: true; icon: "window-full"; hint: "Full window  " + (Desk.mac ? "⌘J" : "Ctrl+J"); onClicked: root.grow() }
            Rectangle {
                // The badge at its edge.
                x: -17; y: 10; width: 34; height: 34; radius: 11
                visible: root.mode === "chat"
                color: Theme.c.raised; border { width: 1; color: Theme.c.ring }
                Mark { anchors.centerIn: parent; size: 24 }
            }
        }
        Item {
            id: modes
            y: box.height + 10; anchors.horizontalCenter: parent.horizontalCenter
            width: two.width + (again.visible ? again.width + 8 : 0); height: 42
            Ground { x: two.x; width: two.width; height: 42; radius: 21 }
            Segments { id: two; bare: true; round: true; height: 42; name: "How to use Dash"; value: root.mode; options: [{ id: "chat", label: "Chat" }, { id: "live", label: "Live" }]; onPicked: id => { root.mode = id; if (id === "chat") root.put(type.input) } }
            Item {
                id: again
                visible: root.talking && !root.spread
                x: two.width + 8; width: 42; height: 42
                Ground { anchors.fill: parent; radius: 21 }
                IconPush { anchors.centerIn: parent; size: 36; icon: root.up ? "chevron-up" : "chevron-down"; above: true; hint: "Show the conversation"; onClicked: root.spread = true }
            }
        }
    }

    Item {
        id: card
        readonly property bool shown: root.spread && root.talking && root.there
        readonly property real want: Math.min(root.free, root.height - root.edge * 2 - group.height - 10, 460, talk.contentHeight + 46)
        x: group.x; width: root.wide; height: Math.max(120, want)
        y: root.up ? group.y - 10 - height : group.y + group.height + 10
        Behavior on height { enabled: Theme.motion && card.opacity === 1; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        onHeightChanged: { if (shown) root.shape_() }
        onShownChanged: if (shown) { Desk.shape(root, 0, 0, root.width, root.height); cut.restart() } else cut.restart()
        visible: opacity > 0
        opacity: shown ? 1 : 0
        scale: shown ? 1 : 0.95
        transformOrigin: root.up ? Item.Bottom : Item.Top
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
        Behavior on scale { enabled: Theme.motion; NumberAnimation { duration: 350; easing { type: Easing.BezierSpline; bezierCurve: [0.27, 1.06, 0.18, 1, 1, 1] } } }
        Ground { anchors.fill: parent }
        Row {
            anchors { right: parent.right; rightMargin: 13; top: parent.top; topMargin: 9 } spacing: 2; z: 2
            IconPush { icon: "plus"; hint: "New chat"; onClicked: { Live.clear(); root.spread = false; root.put(type.input) } }
            IconPush { icon: "x"; hint: "Close the conversation"; onClicked: { root.spread = false; root.put(type.input) } }
        }
        Scroll {
            id: talk
            anchors { fill: parent; topMargin: 42; bottomMargin: 4 }
            edge: 24; rightward: 24; lead: 4; crisp: true; under: 14
            Talk { id: lines; awake: root.on; width: parent.width; onAbout: root.open("profile") }
        }
    }
}
