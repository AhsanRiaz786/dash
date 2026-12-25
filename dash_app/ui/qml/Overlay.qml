import QtQuick
import Dash

// The small window above other apps. A pill while it listens, a card when there is an answer.
Window {
    id: root
    objectName: "overlay"
    readonly property QtObject pal: Prefs.v.overlay_theme === "light" ? Theme.day : Prefs.v.overlay_theme === "dark" ? Theme.night : Theme.c
    readonly property string corner: Prefs.v.overlay_corner
    readonly property bool low: corner.startsWith("bottom")
    readonly property bool left: corner.endsWith("left")
    readonly property int edge: 22                       // room for the shadow
    property bool away: false                            // left out of its own screen picture
    property bool dismissed: false                       // hidden by the person
    property bool open: false                            // card rather than pill
    property bool help: false
    property string message: ""
    property string messageIcon: ""
    readonly property var turn: Live.turn
    readonly property string status: turn?.status ?? ""
    readonly property bool pinned: Prefs.v.overlay_pinned
    readonly property bool wanted: !dismissed && (open || Live.on || message !== "")

    function tell(text, icon) { message = text; messageIcon = icon; quiet.restart() }
    function shortcut(name) {
        if (name === "hide") { if (wanted) dismissed = true; else { dismissed = false; if (Live.count) reveal(); else if (!Live.on) tell("Nothing to show yet. Start listening first.", "info") } }
        else if (name === "help") { help = !help; dismissed = false; open = help || open; if (help) fade.stop(); else hold() }
        else if (name === "pin") { Prefs.set("overlay.pinned", !pinned); tell(pinned ? "Pinned. Answers stay until you close them." : "Unpinned.", pinned ? "pin" : "pin-off") }
        else if (["back", "forward", "recall"].includes(name) && Live.count) reveal()
        else if (name === "clear") { open = false; tell("Cleared. Dash starts fresh.", "check") }
        else if (name === "listen" && Live.on) dismissed = false
    }
    function reveal() { help = false; dismissed = false; open = true; hold() }
    function hold() { fade.stop(); if (!pinned && !help && !hover.hovered && (status === "done" || status === "failed" || status === "stopped")) fade.restart() }

    onPinnedChanged: hold()
    Connections {
        target: Live
        function onAsked() { root.reveal() }
        function onAnswered() { root.hold() }
        function onTurn_changed() { if (!Live.count) root.open = false }
    }
    Timer { id: fade; interval: Prefs.v.overlay_seconds * 1000; onTriggered: root.open = false }
    Timer { id: quiet; interval: 3000; onTriggered: root.message = "" }

    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
    color: "transparent"
    title: "Dash overlay"
    visible: (wanted || body.opacity > 0.01) && !away

    // Place it. The window grows at once and shrinks after the card has settled.
    readonly property var display: Application.screens.find(s => s.name === Prefs.v.overlay_screen) ?? Application.screens[0]
    readonly property real bound: display.height * Prefs.v.overlay_max_height / 100
    readonly property real want: body.goal
    property real room: 60
    onWantChanged: { if (want > room) room = want; settle.restart() }
    Timer { id: settle; interval: Theme.ms(420) + 10; onTriggered: root.room = root.want }
    width: Prefs.v.overlay_width + edge * 2
    height: room + edge * 2
    screen: display
    readonly property bool custom: corner === "custom"
    x: custom ? Prefs.v.overlay_x : left ? display.virtualX + 12 - edge + 8 : display.virtualX + display.desktopAvailableWidth - width - 12 + edge - 8
    y: custom ? Prefs.v.overlay_y : low ? display.virtualY + display.desktopAvailableHeight - height - 12 + edge - 8 : display.virtualY + 12 - edge + 8

    Item {
        id: body
        readonly property real pillWidth: Math.min(pill.implicitWidth + 30, root.width - root.edge * 2)
        readonly property real goal: root.open ? Math.min(root.bound, card.implicitHeight) : 44
        width: root.open ? root.width - root.edge * 2 : pillWidth
        height: goal
        x: root.left ? root.edge : root.width - root.edge - width
        y: root.low ? root.height - root.edge - height : root.edge
        opacity: root.wanted ? 1 : 0
        scale: root.wanted ? 1 : 0.94
        transformOrigin: root.low ? (root.left ? Item.BottomLeft : Item.BottomRight) : (root.left ? Item.TopLeft : Item.TopRight)
        Behavior on width { enabled: Theme.motion; SpringAnimation { spring: 4.2; damping: 0.46; mass: 0.7; epsilon: 0.3 } }
        Behavior on height { enabled: Theme.motion; SpringAnimation { spring: 4.2; damping: 0.5; mass: 0.7; epsilon: 0.3 } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(170) } }
        Behavior on scale { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } }
        onWidthChanged: place.restart()
        onHeightChanged: place.restart()
        // Clicks next to the pill belong to the app below it.
        Timer { id: place; interval: 60; onTriggered: Desk.shape(root, body.x - root.edge, body.y - root.edge, body.width + root.edge * 2, body.height + root.edge * 2) }

        Lifted {
            anchors.fill: parent
            radius: root.open ? 18 : 22
            pal: root.pal
            color: Qt.alpha(root.pal.panel, Prefs.v.overlay_opacity / 100)
            Behavior on radius { NumberAnimation { duration: Theme.ms(200) } }
        }
        VoiceGlow {
            // A voice lifts the light. When an answer takes a while, the light travels instead.
            anchors.fill: parent
            corner: root.open ? 18 : 22; reach: root.open ? 46 : 26
            on: Live.on && Live.state !== "starting" && !working; level: Live.level
            working: root.open && root.status === "thinking" && slow.done
            Timer { id: slow; property bool done: false; interval: 3000; running: root.status === "thinking"; onRunningChanged: if (running) done = false; onTriggered: done = true }
        }
        HoverHandler { id: hover; onHoveredChanged: root.hold() }
        DragHandler {
            target: null
            property point from
            onActiveChanged: if (active) from = Qt.point(root.x, root.y)
                             else { Prefs.set("overlay.x", root.x); Prefs.set("overlay.y", root.y); Prefs.set("overlay.corner", "custom") }
            onActiveTranslationChanged: if (active) { root.x = from.x + (centroid.scenePosition.x - centroid.scenePressPosition.x) + (root.x - from.x); root.y = root.y + (centroid.scenePosition.y - centroid.scenePressPosition.y) }
        }

        Row {
            id: pill
            x: 15; height: 44
            spacing: 11
            opacity: root.open ? 0 : 1
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.ms(130) } }
            Orb { visible: root.message === ""; anchors.verticalCenter: parent.verticalCenter; side: 20; ink: root.pal.brand; mode: Live.state === "starting" ? "thinking" : Live.heard && !Live.waiting ? "writing" : "rest" }
            Icon { visible: root.message !== ""; name: root.messageIcon; size: 16; color: root.pal.warm; anchors.verticalCenter: parent.verticalCenter }
            Status {
                anchors.verticalCenter: parent.verticalCenter
                busy: root.message === "" && Live.state === "starting"
                width: Math.min(implicitWidth, root.width - root.edge * 2 - 84)
                elide: Text.ElideRight; wrapMode: Text.NoWrap
                pal: root.pal; kind: "strong"; font.weight: Font.Medium; font.pixelSize: 13
                text: root.message || (Live.waiting ? "Press Ask to answer" : Live.heard) || ({ starting: "Getting ready", hearing: "Hearing you" })[Live.state] || "Listening"
            }
            Push { visible: Live.waiting && !root.message; small: true; kind: "warm"; text: "Ask"; next: true; pal: root.pal; height: 28; anchors.verticalCenter: parent.verticalCenter; onClicked: Live.ask_waiting() }
        }

        Item {
            id: card
            anchors.fill: parent
            implicitHeight: head.height + (root.help ? keys.implicitHeight + 28 : asked.height + words.contentHeight + 32)
            opacity: root.open ? 1 : 0
            visible: opacity > 0
            clip: true
            Behavior on opacity { NumberAnimation { duration: Theme.ms(root.open ? 260 : 110) } }

            Item {
                id: head
                width: parent.width; height: 46
                Orb { x: 18; anchors.verticalCenter: parent.verticalCenter; side: 22; ink: root.pal.brand; mode: root.help ? "rest" : ({ thinking: "thinking", writing: "writing" })[root.status] ?? "rest" }
                Status {
                    busy: !root.help && root.message === "" && (root.status === "thinking" || root.status === "writing")
                    x: 51; anchors.verticalCenter: parent.verticalCenter
                    pal: root.pal; kind: "label"; color: root.pal.soft; wrapMode: Text.NoWrap; elide: Text.ElideRight
                    width: tools.x - x - 8
                    text: root.message || (root.help ? "Shortcuts" : ({ thinking: "Thinking", writing: "Answering", failed: "No answer", stopped: "Stopped",
                        done: (root.turn?.provider ?? "").replace(/^./, c => c.toUpperCase()) + ", " + (root.turn?.seconds ?? 0) + " s" })[root.status] ?? "")
                }
                Row {
                    id: tools
                    anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter }
                    IconPush { visible: !root.help && Live.count > 1; pal: root.pal; size: 30; iconSize: 16; icon: "chevron-left"; hint: "Earlier answer"; enabled: Live.index > 0; onClicked: Live.move(-1) }
                    IconPush { visible: !root.help && Live.count > 1; pal: root.pal; size: 30; iconSize: 16; icon: "chevron-right"; hint: "Later answer"; enabled: Live.index < Live.count - 1; onClicked: Live.move(1) }
                    CopyPush { visible: !root.help && root.status === "done"; pal: root.pal; value: root.turn?.text ?? "" }
                    IconPush { visible: root.status === "thinking" || root.status === "writing"; pal: root.pal; size: 30; iconSize: 14; icon: "square"; hint: "Stop this answer"; onClicked: Live.cancel() }
                    IconPush { pal: root.pal; size: 30; iconSize: 15; icon: "pin"; on: root.pinned; fill: root.pinned; hint: root.pinned ? "Unpin" : "Keep answers open"; onClicked: Prefs.set("overlay.pinned", !root.pinned) }
                    IconPush { pal: root.pal; size: 30; iconSize: 16; icon: "x"; hint: "Close"; onClicked: { root.help = false; root.open = false } }
                }
            }
            Item {
                id: asked
                visible: !root.help
                x: 18; y: head.height - 2; width: parent.width - 36
                height: ask.implicitHeight + 9
                Txt { id: ask; width: parent.width; pal: root.pal; kind: "small"; color: root.pal.faint; maximumLineCount: 2; elide: Text.ElideRight; text: root.turn?.question ?? "" }
            }
            Flickable {
                id: words
                visible: !root.help
                anchors { left: parent.left; right: parent.right; top: asked.bottom; bottom: parent.bottom; leftMargin: 18; rightMargin: 18; bottomMargin: 16 }
                clip: true
                contentHeight: reply.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                property int seen: -1
                readonly property int number: root.turn?.id ?? -1
                onNumberChanged: contentY = 0
                Column {
                    id: reply
                    width: parent.width
                    spacing: 10
                    Answer { width: parent.width; pieces: Live.pieces; pal: root.pal; size: Prefs.v.overlay_text_size }
                    Txt { visible: !!root.turn?.fell_back; width: parent.width; pal: root.pal; kind: "small"; text: (root.turn?.fell_back ?? "").replace(/^./, c => c.toUpperCase()) + " did not answer, so Dash asked the next one." }
                    Column {
                        visible: root.status === "failed"
                        width: parent.width
                        spacing: 4
                        Txt { width: parent.width; pal: root.pal; kind: "strong"; text: root.turn?.problem?.title ?? "" }
                        Txt { width: parent.width; pal: root.pal; kind: "small"; color: root.pal.soft; text: root.turn?.problem?.fix ?? "" }
                        Item { width: 1; height: 4 }
                        Push { visible: root.turn?.source !== "screen"; pal: root.pal; small: true; text: "Ask again"; icon: "refresh-cw"; onClicked: Live.again() }
                    }
                }
            }
            ShortcutList { id: keys; visible: root.help; x: 18; y: head.height; width: parent.width - 36; pal: root.pal; short_: true }
        }
    }
}
