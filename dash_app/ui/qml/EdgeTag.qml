import QtQuick
import QtQuick.Effects
import Dash

// The small sign that Dash is there. It sits on an edge of the screen, opens under the pointer,
// and falls back to the nearest edge when it is let go.
Window {
    id: root
    objectName: "tag"
    property var answers: null            // the answer window, which says the same while it is there
    property bool ready: false            // not during the setup or the opening
    signal opened()
    readonly property QtObject pal: Theme.card
    readonly property string phase: Dictate.phase
    readonly property bool busy: phase !== "off"
    readonly property bool calling: !busy && ready && !!Calls.offer.kind       // a call began, or seems to be over
    readonly property bool wanted: busy || calling || ready && Prefs.v.tag_on && !(Live.on && answers.wanted)
    readonly property bool wide: !busy && !calling && !dragged && !flying && (over.hovered || linger.running)
    transientParent: null
    title: "Dash"
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
    color: "transparent"
    width: 420; height: 190
    visible: (wanted || body.opacity > 0.01) && !answers.away
    onVisibleChanged: if (visible) { Desk.guard(root); place.restart() }
    onWantedChanged: if (wanted && !busy) drop()

    // Where it rests: an edge of a screen, and how far along that edge.
    readonly property var display: Application.screens.find(s => s.name === Prefs.v.tag_screen) ?? Application.screens[0]
    readonly property rect room: { display.desktopAvailableWidth; display.desktopAvailableHeight; display.virtualX; display.virtualY; return Desk.room(display.name) }
    readonly property string side: Prefs.v.tag_side
    readonly property bool upright: side === "left" || side === "right"
    readonly property int gap: 6
    function along(from, size, mine) { return from + gap + mine / 2 + Prefs.v.tag_at * Math.max(0, size - gap * 2 - mine) }
    /** The middle of a tag of this size at its edge. */
    function spot(w, h) {
        return Qt.point(side === "left" ? room.x + gap + w / 2 : side === "right" ? room.x + room.width - gap - w / 2 : along(room.x, room.width, w),
                        side === "top" ? room.y + gap + h / 2 : side === "bottom" ? room.y + room.height - gap - h / 2 : along(room.y, room.height, h))
    }
    // The window stands still while the tag grows inside it, away from the edge. Moving both at once would tremble.
    readonly property point home: spot(body.kinds.rest[0], body.kinds.rest[1])
    function aside(w, h) { if (dragged || flying) return Qt.point(0, 0); const to = spot(w, h); return Qt.point(Math.round(to.x - home.x), Math.round(to.y - home.y)) }
    property bool dragged: false
    property bool flying: false
    property point centre                 // while it is held or falls
    readonly property point now: dragged || flying ? centre : home
    screen: display
    x: Math.round(now.x - width / 2)
    y: Math.round(now.y - height / 2)

    // The fall. It is pulled to one edge, bounces there a few times, and glides along it until it has no speed left.
    property point speed
    property string towards: "bottom"
    property rect land
    property real squash: 0
    property real since: 0
    readonly property real pull: 5200
    readonly property real give: 0.52
    function drop() {
        if (!Theme.motion || dragged || flying) return
        land = room; towards = side
        const far = 150
        const from = spot(body.width, body.height)
        centre = Qt.point(from.x + (side === "left" ? far : side === "right" ? -far : 0), from.y + (side === "top" ? far : side === "bottom" ? -far : 0))
        speed = Qt.point(0, 0); since = 0; flying = true
    }
    function let_go() {
        const s = Application.screens.find(s => centre.x >= s.virtualX && centre.x < s.virtualX + s.width && centre.y >= s.virtualY && centre.y < s.virtualY + s.height) ?? display
        land = Desk.room(s.name)
        // The edge it was heading for.
        const x = centre.x + speed.x * 0.16, y = centre.y + speed.y * 0.16
        const ways = [["left", x - land.x], ["right", land.x + land.width - x], ["top", y - land.y], ["bottom", land.y + land.height - y]]
        towards = ways.reduce((a, b) => b[1] < a[1] ? b : a)[0]
        since = 0
        flying = true
        dragged = false
        Prefs.set("tag.screen", s.name)
        if (!Theme.motion) arrive()
    }
    function arrive() {
        const w = land.width - gap * 2 - body.width, h = land.height - gap * 2 - body.height
        const at = towards === "left" || towards === "right" ? (centre.y - land.y - gap - body.height / 2) / Math.max(1, h) : (centre.x - land.x - gap - body.width / 2) / Math.max(1, w)
        Prefs.set("tag.side", towards)
        Prefs.set("tag.at", Math.max(0, Math.min(1, at)))
        flying = false
    }
    function step(dt) {
        const flat = towards === "left" || towards === "right"
        const low = Qt.point(land.x + gap + body.width / 2, land.y + gap + body.height / 2), high = Qt.point(land.x + land.width - gap - body.width / 2, land.y + land.height - gap - body.height / 2)
        const sign = towards === "right" || towards === "bottom" ? 1 : -1
        let p = flat ? centre.x : centre.y, v = flat ? speed.x : speed.y, q = flat ? centre.y : centre.x, u = flat ? speed.y : speed.x
        const floor = flat ? (sign > 0 ? high.x : low.x) : sign > 0 ? high.y : low.y
        const from = flat ? low.y : low.x, to = flat ? high.y : high.x
        v += sign * pull * dt; p += v * dt
        let resting = false
        if ((p - floor) * sign >= 0) {
            p = floor
            const hit = Math.abs(v)
            if (hit < 170) { v = 0; resting = true } else { v = -v * give; squash = Math.min(0.36, hit / 6500); settle.restart() }
        }
        u *= Math.exp(-(resting ? 7 : 1.8) * dt); q += u * dt
        if (q < from) { q = from; u = Math.abs(u) * 0.6 } else if (q > to) { q = to; u = -Math.abs(u) * 0.6 }
        centre = flat ? Qt.point(p, q) : Qt.point(q, p)
        speed = flat ? Qt.point(v, u) : Qt.point(u, v)
        since += dt
        if (resting && Math.abs(u) < 24 || since > 4) arrive()
    }
    FrameAnimation { running: root.flying && root.visible; onTriggered: { let left = Math.min(0.05, frameTime); while (left > 0 && root.flying) { const dt = Math.min(0.008, left); root.step(dt); left -= dt } } }
    SpringAnimation { id: settle; target: root; property: "squash"; to: 0; spring: 5; damping: 0.22; mass: 0.6; epsilon: 0.002 }

    Timer { id: linger; interval: 450 }
    Item {
        id: body
        readonly property var kinds: ({ rest: [46, 30], wide: [132, 44], opening: [172, 44], recording: [172, 44], writing: [172, 44], typed: [96, 44], call: [Math.min(root.width - 60, about.implicitWidth + 16), 44] })
        readonly property string kind: root.busy ? root.phase : root.calling ? "call" : root.wide ? "wide" : "rest"
        readonly property var goal: kinds[kind] ?? kinds.rest
        width: goal[0]; height: goal[1]
        readonly property point off: root.aside(width, height)
        x: root.width / 2 + off.x - width / 2
        y: root.height / 2 + off.y - height / 2
        /** 0 at rest, 1 when there is room for the buttons. */
        readonly property real open: Math.max(0, Math.min(1, (width - kinds.rest[0]) / (kinds.wide[0] - kinds.rest[0])))
        opacity: root.wanted ? 1 : 0
        Behavior on width { enabled: Theme.motion; Spring { epsilon: 0.3 } }
        Behavior on height { enabled: Theme.motion; Spring { epsilon: 0.3 } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(170) } }
        onWidthChanged: place.restart()
        onHeightChanged: place.restart()
        // Clicks next to it belong to the app below. While it is open there is room for the names of its buttons.
        // The room is made before it grows and taken back after it has shrunk, so that nothing of it is ever cut off.
        function cover(before) {
            const [w, h] = kinds[kind], to = root.aside(w, h), m = kind === "rest" ? 16 : 52
            let left = root.width / 2 + to.x - w / 2 - m, top = root.height / 2 + to.y - h / 2 - m, right = left + w + m * 2, low = top + h + m * 2
            if (before) { left = Math.min(left, x - 16); top = Math.min(top, y - 16); right = Math.max(right, x + width + 16); low = Math.max(low, y + height + 16) }
            left = Math.max(0, left); top = Math.max(0, top)
            Desk.shape(root, left, top, Math.min(root.width, right) - left, Math.min(root.height, low) - top)
        }
        Timer { id: place; interval: 80; onTriggered: body.cover(false) }
        onKindChanged: { cover(true); place.restart() }
        onOffChanged: place.restart()
        // Flat against the edge it hits, and a little longer while it falls.
        transform: Scale {
            readonly property bool flat: root.flying ? root.towards === "left" || root.towards === "right" : root.upright
            readonly property string edge: root.flying ? root.towards : root.side
            readonly property real press: 1 - root.squash
            readonly property real spread: 1 + root.squash * 0.6
            origin.x: edge === "left" ? 0 : edge === "right" ? body.width : body.width / 2
            origin.y: edge === "top" ? 0 : edge === "bottom" ? body.height : body.height / 2
            xScale: flat ? press : spread
            yScale: flat ? spread : press
        }

        RectangularShadow { anchors.fill: parent; offset.y: 5; blur: 18; spread: -4; radius: ground.radius; color: root.pal.shade }
        Pane { id: ground; anchors.fill: parent; radius: height / 2; pal: root.pal }
        HoverHandler { id: over; onHoveredChanged: if (!hovered) linger.restart() }
        DragHandler {
            id: hand
            target: null
            property var trail: []          // where it was in the last moments, for its speed
            onActiveChanged: {
                if (active) { root.centre = Qt.point(root.x + root.width / 2 + body.off.x, root.y + root.height / 2 + body.off.y); trail = [[Date.now(), root.centre]]; root.flying = false; root.dragged = true; body.cover(true); return }
                const at = Date.now(), lately = trail.filter(one => at - one[0] < 110), first = lately[0], last = lately[lately.length - 1], most = 4200
                const time = first ? (at - first[0]) / 1000 : 0
                const fast = way => time < 0.01 ? 0 : Math.max(-most, Math.min(most, way / time))
                root.speed = first ? Qt.point(fast(last[1].x - first[1].x), fast(last[1].y - first[1].y)) : Qt.point(0, 0)
                root.let_go()
            }
            onActiveTranslationChanged: {
                if (!active) return
                root.centre = Qt.point(root.centre.x + centroid.scenePosition.x - centroid.scenePressPosition.x, root.centre.y + centroid.scenePosition.y - centroid.scenePressPosition.y)
                trail = [...trail.slice(-24), [Date.now(), root.centre]]
            }
        }

        component Side: Row {
            property bool on: false
            anchors.centerIn: parent
            spacing: 8
            opacity: on ? 1 : 0
            visible: opacity > 0
            enabled: on
            // As small as the tag is: the buttons grow with it, instead of being uncovered bit by bit.
            scale: Math.min(1, (body.width - 8) / (implicitWidth + 8), body.height / 42)
            Behavior on opacity { NumberAnimation { duration: Theme.ms(on ? 190 : 90) } }
        }
        component Small: IconPush { chip: true; pal: root.pal; size: 32; iconSize: 15; anchors.verticalCenter: parent.verticalCenter }

        Item {
            anchors.fill: parent
            // One mascot: it goes from the middle to its place beside the buttons, and back.
            Puff {
                anchors.centerIn: parent
                anchors.horizontalCenterOffset: -40 * body.open * choices.scale
                size: 28; looks: false
                scale: (24 + 4 * body.open) / 28 * face.scale
                visible: opacity > 0; opacity: root.busy || root.calling ? 0 : 1
                mode: Live.on ? "listening" : near.hovered ? "success" : "idle"
                Behavior on opacity { NumberAnimation { duration: Theme.ms(110) } }
            }
            Side {
                id: choices
                on: body.kind === "wide"
                Item {
                    id: face
                    width: 32; height: 32
                    anchors.verticalCenter: parent.verticalCenter
                    Accessible.role: Accessible.Button; Accessible.name: "Open Dash"; Accessible.onPressAction: root.opened()
                    scale: tap.pressed ? 0.94 : near.hovered ? 1.08 : 1
                    Behavior on scale { enabled: Theme.motion; Spring { lively: true } }
                    HoverHandler { id: near; cursorShape: Qt.PointingHandCursor }
                    TapHandler { id: tap; onTapped: root.opened() }
                    Hint { text: "Open Dash"; shown: near.hovered && !tap.pressed; pal: root.pal; y: root.side === "bottom" ? -height - 13 : parent.height + 13 }
                }
                Small { objectName: "speak"; icon: "mic"; hint: "Speak into any app"; above: root.side === "bottom"; onClicked: Dictate.toggle() }
                Small { icon: Live.on ? "square" : "headphones"; hint: Live.on ? "Stop listening" : "Listen to a meeting"; above: root.side === "bottom"; onClicked: Live.toggle() }
            }
            Side {
                on: ["opening", "recording", "writing"].includes(body.kind)
                Small { icon: "x"; hint: "Cancel"; above: root.side === "bottom"; onClicked: Dictate.cancel() }
                Voice { anchors.verticalCenter: parent.verticalCenter; on: root.phase === "recording"; busy: root.phase === "writing" || root.phase === "opening"; level: Dictate.level; color: root.pal.warm }
                Small { objectName: "finish"; icon: "check"; hint: "Write it"; above: root.side === "bottom"; enabled: root.phase === "recording"; onClicked: Dictate.finish() }
            }
            Side {
                id: about
                property var last: ({})       // stays while it fades
                readonly property var offer: Calls.offer
                onOfferChanged: if (offer.kind) last = offer
                Component.onCompleted: if (offer.kind) last = offer
                on: body.kind === "call"
                Puff { anchors.verticalCenter: parent.verticalCenter; size: 30; looks: false; mode: about.on ? "success" : "idle" }
                Txt { anchors.verticalCenter: parent.verticalCenter; text: about.last.text ?? ""; color: root.pal.ink; kind: "strong"; wrapMode: Text.NoWrap }
                Push { objectName: "join"; anchors.verticalCenter: parent.verticalCenter; small: true; kind: "main"; pal: root.pal; text: about.last.kind === "over" ? "Finish" : "Listen"; icon: about.last.kind === "over" ? "check" : "headphones"; onClicked: Calls.accept() }
                Small { icon: "x"; hint: about.last.kind === "over" ? "Keep listening" : "Not now"; above: root.side === "bottom"; onClicked: Calls.dismiss() }
            }
            Side {
                on: body.kind === "typed"
                Puff { anchors.verticalCenter: parent.verticalCenter; size: 30; looks: false; mode: "success" }
                CopyPush { chip: true; pal: root.pal; size: 32; above: root.side === "bottom"; anchors.verticalCenter: parent.verticalCenter; value: Dictate.last }
            }
        }
    }
}
