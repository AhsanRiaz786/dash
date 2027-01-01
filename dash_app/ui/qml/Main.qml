import QtQuick
import Dash
import "pages"

Window {
    id: root
    property alias overlay: overlay
    property string page: "session"
    property string section: "general"
    property int meeting: -1             // the one to open on the Meetings page
    property string seek: ""             // the field to show on the Profile page
    property bool quitting: false
    property bool welcome: !Prefs.v.app_welcomed
    // The keyboard is in use, so show where it is.
    property bool keyboard: false
    property real lastPress: 0
    property point lastSpot

    property bool switching: false       // the list of models opens as soon as its button is there
    function open(name) {
        // During the welcome there is one place to choose who answers.
        if (welcome) { if (["settings.accounts", "switch"].includes(name)) hello.item?.go(hello.item.steps.indexOf("Answers")); return }
        if (name === "switch") {
            if (!Accounts.ready) { open("settings.accounts"); return }
            if (page !== "ask") page = "session"
            switching = true
        }
        else if (name.startsWith("meetings.")) { meeting = Number(name.split(".")[1]); page = "meetings" }
        else if (name.startsWith("profile.")) { seek = name.split(".")[1]; page = "profile" }
        else if (name === "settings" || !name.includes(".")) page = name
        else { section = name.split(".")[1]; page = name.split(".")[0] }
    }
    property alias answers: overlay
    signal resumed()                     // another conversation is on the page
    function talk(id) {
        if (id && !Live.carry_on(id)) { say("Your history is busy. Try again in a moment.", "triangle-alert"); return }
        page = "ask"
        if (id) resumed()
    }
    function begin() { Live.clear(); page = "ask"; resumed() }
    property Item free: null             // the buttons of a page, which no message may cover
    function say(text, icon, action, then, topic) { toasts.lift = above(); toasts.say(text, icon, action, then, topic) }
    onFreeChanged: settled.restart()
    Timer { id: settled; interval: Theme.ms(360) + 40; onTriggered: toasts.lift = root.above() }
    function above() {
        if (!free || !free.visible) return 0
        const top = free.mapToItem(stage, 0, 0).y, edge = height - 22 - 42
        return top + free.height > edge && top < height ? height - 22 - top + 12 : 0
    }
    // Puts the keyboard somewhere. Whether its ring shows stays as it was.
    function put(item) { const was = keyboard; item.forceActiveFocus(); keyboard = was }
    // The same, unless the person is somewhere already. A page that is on its way out does not count.
    function rest(item) {
        const now = activeFocusItem
        let up = now
        while (up && up.front !== false) up = up.parent
        if (up || !now || !now.visible || !now.activeFocusOnTab) put(item)
    }
    function hush(topic) { toasts.clear(topic) }
    // The menu shows Feedback and a waiting update, except in a call, a recording or a dialog.
    readonly property bool quiet: !Live.on && Coach.phase !== "recording" && !confirm.opened && !news.active
    // Not while something else asks for attention: a call, an answer, a dialog or the release cards.
    readonly property bool calm: quiet && !(overlay.wanted && (overlay.open || overlay.sampling))
    // A few moments can be heard. Never while Dash listens or records: it would hear itself, and so would the call.
    readonly property bool hears: Live.state !== "off" || Coach.phase === "opening" || Coach.phase === "recording"
    readonly property string practice: Coach.phase
    onHearsChanged: if (!hears && Coach.phase !== "writing") chime("stopped")
    onPracticeChanged: if (practice === "feedback" || practice === "summary") chime("ready")
    function chime(name) { if (!hears) Desk.chime(name) }
    readonly property string spot: welcome ? "setup/" + (hello.item?.spot ?? "") : page === "session" ? "live" : page === "settings" ? "settings/" + section : page
    function feedback(kind) { Desk.feedback(kind, spot); say("The feedback page opens in your browser", "external-link") }
    function ask(title, note, action, then, icon, keep, gentle) { confirm.ask(title, note, action, then, icon, keep, gentle) }

    readonly property bool menuless: side.folded      // the menu shows no conversations
    // The bar in front of other apps takes the place of this window, and gives it back.
    function shrink() { if (welcome || greeting || Updates.must) return; bar.begin(); root.hide() }
    function come() { visible = true; raise(); requestActivate() }
    onVisibleChanged: if (visible) bar.on = false
    Shortcut { sequence: "Ctrl+J"; enabled: !root.welcome; onActivated: root.shrink() }
    Shortcut { sequence: "Ctrl+N"; enabled: !root.welcome; onActivated: root.begin() }

    width: 1060
    height: 740
    minimumWidth: 780
    minimumHeight: 580
    visible: false
    title: "Dash"
    color: Theme.c.bg
    property bool greeting: Desk.greets && Theme.motion      // the opening is on screen
    property bool covered: greeting                         // and its sheet still hides everything

    onActiveFocusItemChanged: if (Date.now() - lastPress > 180) keyboard = true
    onClosing: close => {
        if (quitting) return
        // Closing the welcome means "not now", so nothing keeps running behind it.
        if (Prefs.v.app_keep_running && Desk.has_tray && !welcome) overlay.tell("Still open " + Desk.tray_place + ". " + (Live.on ? "Still listening." : "Not listening."), "power")
        else Qt.callLater(Qt.quit)
    }

    Item {
        anchors.fill: parent
        z: 1000
        PointHandler {
            acceptedButtons: Qt.AllButtons
            onActiveChanged: if (active) { root.lastPress = Date.now(); root.keyboard = false; root.lastSpot = point.scenePosition; if (liquid.flows) { Theme.pond.poke = root.lastSpot; ring.restart() } }
        }
        Item {
            // The liquid of the glass theme: it drifts while the window is used, and stands still otherwise.
            id: liquid
            readonly property bool flows: Theme.c.glass && Theme.motion && (root.active && root.visible || bar.active && bar.visible)
            Timer { interval: 33; repeat: true; running: liquid.flows; onTriggered: Theme.pond.time += 0.033 }
            NumberAnimation { id: ring; target: Theme.pond; property: "wave"; from: 0.01; to: 2.2; duration: 2190; onFinished: Theme.pond.wave = 0 }
            property real x_: follow.hovered ? follow.point.position.x : -400
            property real y_: follow.hovered ? follow.point.position.y : Theme.pond.y
            onX_Changed: if (flows) Theme.pond.x = x_
            onY_Changed: if (flows) Theme.pond.y = y_
            Behavior on x_ { enabled: liquid.flows; Spring { lively: true; epsilon: 0.5 } }
            Behavior on y_ { enabled: liquid.flows; Spring { lively: true; epsilon: 0.5 } }
        }
        HoverHandler { id: follow; enabled: liquid.flows; acceptedDevices: PointerDevice.Mouse }
    }

    Item {
    id: stage
    anchors.fill: parent
    // The window comes up a little as the sheet leaves it.
    readonly property real away: root.greeting ? 1 - (start.item?.gone ?? 0) : 0
    transform: Translate { y: stage.away * 70 }
    Rectangle { anchors.fill: parent; color: Theme.c.bg }
    Glass { lens: 0 }
    Loader { id: hello; anchors.fill: parent; active: root.welcome; source: "pages/Welcome.qml" }
    Timer {
        // Reads the other pages while nothing happens, so that the first press on one is quick too.
        property var read: []
        interval: 700; running: !root.welcome && root.visible && !root.greeting
        onTriggered: read = ["pages/Ask", "pages/Meetings", "pages/Meeting", "pages/Practice", "pages/History", "pages/Documents", "pages/Profile", "pages/Settings", "settings/General", "settings/Answers", "settings/ProviderKeys", "settings/Listening", "settings/Overlay", "settings/Shortcuts", "settings/Privacy"].map(name => Qt.createComponent(Qt.resolvedUrl(name + ".qml"), Component.Asynchronous))
    }
    Timer {
        // Then builds the ones that take longest, one by one, before anybody asks for them.
        property var next: ["ask", "settings", "practice", "profile", "session"]
        interval: 900; repeat: true; running: !root.welcome && root.visible && !root.greeting && next.length > 0
        onTriggered: { view.ahead(next[0]); next = next.slice(1) }
    }
    Item {
        id: shell
        anchors.fill: parent
        visible: !root.welcome
        Sidebar {
            id: side
            readonly property bool cramped: root.width < 900
            onShrink: root.shrink()
            readonly property bool folded: cramped || Prefs.v.app_slim
            readonly property int goal: folded ? 68 : 214
            width: goal
            Behavior on width { enabled: Theme.motion && side.settled; NumberAnimation { duration: 320; easing { type: Easing.BezierSpline; bezierCurve: [0.2, 0, 0, 1, 1, 1] } } }
            height: parent.height
            narrow: folded
            foldable: !cramped
            onFold: Prefs.set("app.slim", !Prefs.v.app_slim)
            page: root.page
            onPicked: id => root.page = id
            onTalk: id => root.talk(id)
            onBegin: root.begin()
            Shortcut { sequence: "Ctrl+B"; enabled: side.foldable && !root.welcome; onActivated: side.fold() }
            Connections { target: root; function onPageChanged() { Next.did(root.page) } }
            Connections { target: Notes; property bool taking: false; function onChanged() { if (Notes.taking && !taking) Next.did("notes"); taking = Notes.taking } }
        }
        Swap {
            id: view
            // The page takes its new width once and then only glides along with the menu. Words that wrap anew in every picture would stutter.
            x: side.width; width: parent.width - side.goal; height: parent.height
            active: !root.welcome
            readonly property var pages: ["Session", "Ask", "History", "Meetings", "Practice", "Documents", "Profile", "Settings"]
            readonly property int at: pages.findIndex(name => name.toLowerCase() === root.page)
            function file(at) { return Qt.resolvedUrl("pages/" + pages[at] + ".qml") }
            function ahead(name) { const at = pages.findIndex(one => one.toLowerCase() === name); prepare(file(at), at) }
            show: ({ page: file(at), at: at })
        }
        Loader {
            id: news
            // Release cards, only for people who used an earlier version.
            anchors.fill: parent
            z: 50
            active: !root.welcome && !root.covered && Prefs.v.app_seen_edition !== Desk.edition
            source: "news/WhatsNew.qml"
        }
    }
    }
    Loader {
        // Never in the middle of a call or an answer.
        active: Updates.card && root.calm && !root.welcome
        z: 55; anchors { right: parent.right; bottom: parent.bottom; margins: 22 }
        sourceComponent: UpdateCard {}
    }
    Loader { anchors.fill: parent; z: 950; active: Updates.must && !Live.on && Coach.phase !== "recording"; sourceComponent: UpdateWall {} }
    Loader {
        id: start
        property Item was: null
        anchors.fill: parent; z: 980; active: root.greeting
        sourceComponent: Opening { onLifting: { root.covered = false; root.chime("opened") } onDone: { root.greeting = false; if (start.was) root.put(start.was) } }
        Component.onCompleted: { was = root.activeFocusItem; if (item) item.forceActiveFocus() }
    }
    Spread { id: spread; z: 900; stage: stage; Component.onCompleted: Theme.painter = () => { from = Date.now() - root.lastPress < 900 ? root.lastSpot : Qt.point(36, 38); change() } }
    Toasts { id: toasts; z: 60; anchors { bottom: parent.bottom; bottomMargin: root.welcome ? 92 : 22 + lift; horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: (root.welcome ? 0 : side.width) / 2 } }
    Confirm { id: confirm }

    Overlay { id: overlay; elsewhere: bar.on; chatting: root.active && root.page === "ask" && !root.welcome; onSwitched: bar.hushed = !bar.hushed }
    Bar { id: bar; home: root; answers: overlay }
    EdgeTag { id: tag; answers: overlay; ready: !root.welcome && !root.greeting; onOpened: Desk.wanted("") }
    Loader { active: frame.there; sourceComponent: ScreenFrame { on: frame.on; onGone: Qt.callLater(() => frame.there = frame.on); level: Dictate.level; steady: !Dictate.on; display: Dictate.on ? tag.display : overlay.display; hide: overlay.away } }
    QtObject { id: frame; property bool there: false; readonly property bool on: Prefs.v.frame_on && (Dictate.on || Live.on) && Desk.see_through(); onOnChanged: if (on) there = true }
    Region { id: region }
    Connections {
        target: Desk
        function onNotice(text, icon) { if (root.active) root.say(text, icon); else overlay.tell(text, icon) }
        function onPicking(box) { region.show(box) }
    }
    Connections {
        // One message for everything deleted in a row, and one press that brings it all back.
        id: lost
        property var ids: []
        target: Past
        function onRemoved(id) {
            ids = toasts.has("deleted") ? [...ids, id] : [id]
            const all = ids
            root.say(all.length === 1 ? "Answer deleted" : all.length + " answers deleted", "trash-2", "Undo", () => all.forEach(one => Past.undo(one)), "deleted")
        }
    }
    Connections {
        target: Notes
        function onNoted(id, title, mine) {
            root.chime("ready")
            if (root.page === "meetings" && root.active) return
            const text = "Notes ready" + (mine ? ", " + mine + (mine === 1 ? " task for you" : " tasks for you") : "")
            if (root.active) root.say(text, "list-checks", "Open", () => root.open("meetings." + id)); else overlay.tell(text, "list-checks")
        }
        function onFailed(text) { root.say(text, "triangle-alert") }
    }
    readonly property string look: Theme.c.bg + " " + Theme.c.field + " " + Theme.c.ink
    onLookChanged: tint()
    function tint() { Desk.tint(root, (Theme.c.bold ? Theme.c.field : Theme.c.bg).toString(), Theme.c.ink.toString()) }
    Component.onCompleted: { if (!Desk.start_hidden || !Prefs.v.app_welcomed) root.show(); tint(); if (Prefs.v.app_welcomed) Desk.look_again() }
}
