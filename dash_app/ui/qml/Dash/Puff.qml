import QtQuick
import QtQuick.Shapes

// Dash's puff. It rests, leans in to listen, looks up to think, talks, is glad, worries, sleeps, hangs its head or cries.
Item {
    id: root
    property string mode: "idle"    // idle, listening, thinking, answering, success, worried, asleep, gloomy, crying
    property real level: 0          // how loud the voice is, 0 to 1
    property int size: 56
    property bool rim: false
    property bool lit: false        // soft clay under a lamp, for a large one that stands in a room
    readonly property alias air: hops.y     // how far it is off the ground
    property bool looks: true       // follows the pointer over the item it sits on
    readonly property bool sweet: Theme.c.plump     // rosy cheeks, bigger eyes, and three small hearts when it is glad
    readonly property real u: size / 256
    readonly property bool plain: size <= 44
    readonly property bool tiny: size <= 32        // only the body and a bigger face
    readonly property real midX: tiny ? 128 : 150
    readonly property real midY: tiny ? 128 : 130
    readonly property var poses: ({
        idle: {}, listening: { turn: 9, lift: 2, long: 1.14, look: [3, 0], wide: 7, drop: 8, big: 1.08 },
        thinking: { turn: -5, long: 0.9, wag: -8, look: [5, -9], wide: 7, drop: 4 },
        answering: { turn: 4, long: 1.05, look: [3, 1], gap: 1, drop: 20 },
        success: { turn: 6, lift: -10, swell: 1.04, long: 1.1, wag: 8, eyes: -17, wide: 15, high: 14, gap: 1, drop: 24, blush: 1 },
        worried: { turn: -6, long: 0.86, side: 0.45, droop: -14, look: [0, 2], brow: 1, wide: 8, high: 25, drop: -7 },
        asleep: { lift: 8, squash: 0.06, long: 0.74, side: 0.4, droop: -16, eyes: 13, wide: 6, high: 19, drop: 6 },
        gloomy: { turn: -9, lift: 7, squash: 0.03, long: 0.78, side: 0.35, droop: -24, look: [-3, 7], open: 0.74, brow: 1, wide: 9, high: 25, drop: -9 },
        crying: { turn: -3, lift: 9, squash: 0.05, long: 0.7, side: 0.3, droop: -28, look: [0, 3], eyes: 14, brow: 1, wide: 12, high: 29, drop: -15, blush: 0.8 }
    })
    readonly property var pose: Object.assign({ turn: 0, lift: 0, squash: 0, swell: 1, long: 1, side: 1, wag: 0, droop: 0, look: [0, 0], eyes: 0, open: 1, big: 1, brow: 0, wide: 11, high: 18, drop: 13, gap: 0, blush: 0 }, poses[mode])
    readonly property bool shut: pose.eyes !== 0 || lid < 0.3
    property real lid: 1
    property real talk: 1
    property point eye: Qt.point(0, 0)
    readonly property bool awake: visible && Theme.motion && (Window.window?.active ?? false)
    width: size; height: size
    Accessible.ignored: true

    component Bounce: SpringAnimation { spring: 4.2; damping: 0.3; mass: 0.8 }
    component Piece: Image {
        required property string part
        readonly property bool clay: root.lit && !root.plain
        readonly property int fine: clay ? 384 : Math.ceil(root.size * Screen.devicePixelRatio)     // the clay is made once and then only scaled
        anchors.fill: parent; source: "image://puff/" + part + (clay ? "-lit" : ""); mipmap: true; asynchronous: clay
        sourceSize: Qt.size(fine, fine)
    }
    function blink() { if (Theme.motion && !root.pose.eyes) blinking.restart() }
    function dash() { if (Theme.motion) dashing.restart() }    // off to the next thing
    function hop() { if (Theme.motion) hopping.restart() }
    onModeChanged: { blink(); if (mode === "success") { hop(); if (sweet && Theme.motion && !tiny) glad.restart() } }
    Timer { running: root.awake && !root.pose.eyes; repeat: true; interval: 5200; onTriggered: { interval = 4200 + Math.random() * 5200; root.blink() } }
    HoverHandler {
        enabled: root.looks; parent: root.parent
        onPointChanged: { const p = root.mapFromItem(parent, point.position.x, point.position.y); root.eye = Qt.point(Math.max(-1, Math.min(1, (p.x - root.size / 2) / 220)) * 7, Math.max(-1, Math.min(1, (p.y - root.size / 2) / 160)) * 6) }
        onHoveredChanged: if (!hovered) root.eye = Qt.point(0, 0); else root.blink()
    }
    SequentialAnimation {
        id: blinking
        NumberAnimation { target: root; property: "lid"; to: 0; duration: 80 }
        PauseAnimation { duration: 50 }
        NumberAnimation { target: root; property: "lid"; to: 1; duration: 170; easing.type: Easing.OutBack }
    }
    SequentialAnimation {
        id: hopping
        NumberAnimation { target: hops; property: "y"; to: -22 * root.u; duration: 150; easing.type: Easing.OutQuad }
        SpringAnimation { target: hops; property: "y"; to: 0; spring: 5; damping: 0.24; mass: 0.7 }
    }
    SequentialAnimation {
        id: dashing
        NumberAnimation { target: hops; property: "x"; to: 34 * root.u; duration: 130; easing.type: Easing.OutQuad }
        SpringAnimation { target: hops; property: "x"; to: 0; spring: 4.4; damping: 0.24; mass: 0.8 }
    }
    SequentialAnimation {
        running: root.awake && root.mode === "answering"; loops: Animation.Infinite
        onRunningChanged: if (!running) root.talk = 1
        NumberAnimation { target: root; property: "talk"; to: 0.35; duration: 150 }
        NumberAnimation { target: root; property: "talk"; to: 1; duration: 170 }
        NumberAnimation { target: root; property: "talk"; to: 0.6; duration: 130 }
        NumberAnimation { target: root; property: "talk"; to: 0.9; duration: 210 }
    }
    SequentialAnimation {
        // Small sobs.
        running: root.awake && root.mode === "crying"; loops: Animation.Infinite
        onRunningChanged: if (!running) sob.y = 0
        NumberAnimation { target: sob; property: "y"; to: 5 * root.u; duration: 130; easing.type: Easing.OutQuad }
        NumberAnimation { target: sob; property: "y"; to: -2 * root.u; duration: 150; easing.type: Easing.InOutQuad }
        NumberAnimation { target: sob; property: "y"; to: 0; duration: 190 }
        PauseAnimation { duration: 260 }
    }
    Item {
        id: body
        property real puffed: root.mode === "listening" ? 1.02 + Math.min(1, root.level) * 0.1 : root.pose.swell
        width: root.size; height: root.size
        transform: [
            Scale { origin { x: root.midX * root.u; y: 216 * root.u } xScale: 1 + sink.v; yScale: 1 - sink.v },
            Rotation { origin { x: root.midX * root.u; y: 190 * root.u } angle: root.pose.turn; Behavior on angle { enabled: Theme.motion; Bounce {} } },
            Translate { y: root.pose.lift * root.u; Behavior on y { enabled: Theme.motion; Bounce {} } },
            Translate { id: hops },
            Translate { id: sob }
        ]
        QtObject { id: sink; property real v: root.pose.squash; Behavior on v { enabled: Theme.motion; Bounce {} } }
        Behavior on puffed { enabled: Theme.motion; NumberAnimation { duration: 110 } }
        component Lock: Piece {
            // The trail: one long lock, and two that tuck in when the puff is worried or asleep.
            id: lock
            readonly property bool middle: part.startsWith("middle")
            readonly property real off: -anchors.margins
            transform: [
                Scale { origin { x: 120 * root.u + lock.off; y: 130 * root.u + lock.off } xScale: root.pose.long * (lock.middle ? 1 : root.pose.side); Behavior on xScale { enabled: Theme.motion; Bounce {} } },
                Rotation { origin { x: 120 * root.u + lock.off; y: 130 * root.u + lock.off } angle: root.pose.wag + (lock.middle ? root.pose.droop : 0); Behavior on angle { enabled: Theme.motion; SpringAnimation { spring: 2.6; damping: 0.2; mass: 0.9 } } }
            ]
        }
        component Down: Piece { id: down; transform: Scale { origin { x: root.midX * root.u - down.anchors.margins; y: root.midY * root.u - down.anchors.margins } xScale: body.puffed; yScale: body.puffed } }
        Loader {
            // A cream edge all round, for a background as strong as the puff itself.
            anchors.fill: parent; active: root.rim && !root.tiny
            sourceComponent: Item {
                // Drawn on a board one sixteenth larger on every side, so the edge is not cut off.
                Lock { part: "sides-rim"; anchors.margins: -root.size / 16 }
                Lock { part: "middle-rim"; anchors.margins: -root.size / 16 }
                Down { part: "outer-rim"; anchors.margins: -root.size / 16 }
            }
        }
        Lock { visible: !root.tiny; part: "sides" }
        Lock { visible: !root.tiny; part: "middle" }
        Down { part: root.tiny ? "small" : "outer" }
        Piece { visible: !root.plain; part: "inner"; transform: Scale { origin { x: 150 * root.u; y: 130 * root.u } xScale: (1 + body.puffed) / 2; yScale: (1 + body.puffed) / 2 } }
        Piece { part: root.tiny ? "small-heart" : root.plain ? "plain" : "heart" }
        Item {
            id: face
            readonly property real k: root.u * (root.tiny ? 1.4 : root.plain ? 1.16 : 1)
            x: ((root.tiny ? 137 : 163) + root.pose.look[0] + root.eye.x) * root.u; y: ((root.tiny ? 122 : 131) + root.pose.look[1] + root.eye.y) * root.u
            Behavior on x { enabled: Theme.motion; SpringAnimation { spring: 3; damping: 0.4 } }
            Behavior on y { enabled: Theme.motion; SpringAnimation { spring: 3; damping: 0.4 } }
            Repeater {
                model: [-1, 1]
                Item {
                    id: side
                    required property int modelData
                    x: modelData * 26 * face.k
                    Rectangle {
                        x: 18 * side.modelData * face.k - width / 2; y: 20 * face.k - height / 2; width: 21 * face.k; height: 13 * face.k; radius: height / 2
                        color: root.sweet ? "#FFA58A" : "#FFC3A3"; opacity: Math.max(root.pose.blush, root.sweet && !root.tiny ? 0.8 : 0); Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
                    }
                    Rectangle {
                        // A round eye, stretched upright.
                        id: round
                        width: 23.2 * face.k * root.pose.big * (root.sweet && !root.tiny ? 1.12 : 1); height: width; radius: width / 2; x: -width / 2; y: -height / 2
                        color: "#2B130A"; visible: !root.shut; antialiasing: true
                        transform: Scale { origin.y: round.height / 2; yScale: 1.33 * root.pose.open * Math.max(0.1, root.lid) }
                    }
                    Rectangle { visible: !root.shut; width: 7 * face.k; height: width; radius: width / 2; x: 3.8 * face.k - width / 2; y: -5.6 * face.k * root.pose.open * root.lid - height / 2; color: "#FFFFFF"; antialiasing: true }
                    Repeater {
                        // Tears roll down from under the lid and drop off, two on each side.
                        model: root.mode === "crying" && !root.tiny ? 2 : 0
                        Rectangle {
                            id: tear
                            required property int index
                            property real way: 0.3 + index * 0.4
                            width: 14 * face.k * Math.min(1, 0.4 + way * 1.4); height: width * 1.35; radius: width / 2; antialiasing: true
                            x: side.modelData * (3 + 9 * way) * face.k - width / 2; y: (7 + 62 * way * way) * face.k
                            color: "#5FB4EC"; opacity: Math.min(1, way * 8) * Math.min(1, (1 - way) * 4)
                            Rectangle { x: parent.width * 0.24; y: parent.height * 0.44; width: parent.width * 0.26; height: width; radius: width / 2; color: "#FFFFFF"; opacity: 0.8 }
                            NumberAnimation on way { running: root.awake && root.mode === "crying"; from: 0; to: 1; duration: 1050; loops: Animation.Infinite }
                        }
                    }
                    Rectangle {
                        width: 18 * face.k; height: 5 * face.k; radius: height / 2; color: "#2B130A"; antialiasing: true
                        x: side.modelData * face.k - width / 2; y: (root.pose.brow ? -26 : -18) * face.k; rotation: side.modelData * 20; opacity: root.pose.brow
                        Behavior on y { enabled: Theme.motion; Bounce {} }
                        Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
                    }
                }
            }
            Shape {
                id: lines
                property real curve: root.pose.eyes || 7
                property real wide: root.pose.wide
                property real high: root.pose.high
                property real drop: root.pose.drop
                property real gap: root.pose.gap * root.talk
                readonly property real top_: drop + (4 - drop) * gap
                readonly property real low: top_ / 2 + (drop - top_ / 2) * gap
                readonly property real out: wide * (0.5 + 0.4 * gap)
                readonly property real thick: root.plain ? 6.4 : 5
                Behavior on wide { enabled: Theme.motion; Bounce {} }
                Behavior on high { enabled: Theme.motion; Bounce {} }
                Behavior on drop { enabled: Theme.motion; Bounce {} }
                preferredRendererType: Shape.CurveRenderer
                transform: Scale { xScale: face.k; yScale: face.k }
                component Lid: ShapePath {
                    property real at: 0
                    strokeColor: root.shut ? "#2B130A" : "transparent"; strokeWidth: lines.thick + 0.8; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                    startX: at - 11; startY: lines.curve < 0 ? 6 : 1
                    PathQuad { relativeX: 22; relativeY: 0; relativeControlX: 11; relativeControlY: lines.curve }
                }
                Lid { at: -26 }
                Lid { at: 26 }
                ShapePath {
                    // One closed line that opens into a mouth.
                    strokeColor: "#2B130A"; strokeWidth: lines.thick; fillColor: lines.gap > 0.05 ? "#2B130A" : "transparent"
                    capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                    startX: -lines.wide; startY: lines.high
                    PathQuad { x: lines.wide; y: lines.high; controlX: 0; controlY: lines.high + lines.top_ }
                    PathQuad { x: 0; y: lines.high + lines.low; controlX: lines.out; controlY: lines.high + lines.low }
                    PathQuad { x: -lines.wide; y: lines.high; controlX: -lines.out; controlY: lines.high + lines.low }
                }
            }
            Rectangle {
                width: lines.wide * face.k; height: 0.4 * lines.drop * face.k; radius: height / 2; visible: lines.gap > 0.5
                x: -width / 2; y: (lines.high + lines.low - 3) * face.k - height / 2; color: "#FF6A2B"; antialiasing: true
            }
        }
    }
    Repeater {
        // Glad in the soft theme: three hearts rise and are gone.
        model: root.sweet && !root.tiny ? [[58, 70, 0.9, 0], [206, 44, 1.15, 110], [238, 104, 0.75, 220]] : []
        Icon {
            id: heart
            required property var modelData
            property real gone: 1
            name: "heart"; fill: true; size: Math.max(9, 34 * modelData[2] * root.u); color: "#E0622E"
            x: modelData[0] * root.u - width / 2; y: (modelData[1] - 54 * gone) * root.u - height / 2
            opacity: gone >= 1 ? 0 : Math.min(1, gone * 6) * Math.min(1, (1 - gone) * 2.4); visible: opacity > 0
            Connections { target: glad; function onStarted() { rise.restart() } }
            SequentialAnimation { id: rise; PropertyAction { target: heart; property: "gone"; value: 0 } PauseAnimation { duration: heart.modelData[3] } NumberAnimation { target: heart; property: "gone"; to: 1; duration: 1100; easing.type: Easing.OutCubic } }
        }
    }
    PauseAnimation { id: glad; duration: 1 }
    Repeater {
        // Three thoughts, one after the other.
        model: [[206, 30, 6], [226, 20, 8], [246, 9, 9]]
        Rectangle {
            id: thought
            visible: !root.tiny
            required property var modelData
            required property int index
            width: 2 * modelData[2] * root.u; height: width; radius: width / 2; color: "#FF6A2B"; antialiasing: true
            x: modelData[0] * root.u - width / 2; y: modelData[1] * root.u - height / 2
            scale: root.mode === "thinking" ? 1 : 0
            Behavior on scale { enabled: Theme.motion; SequentialAnimation { PauseAnimation { duration: thought.index * 70 } Bounce {} } }
            SequentialAnimation on opacity {
                running: root.awake && !root.tiny && root.mode === "thinking"; loops: Animation.Infinite
                PauseAnimation { duration: thought.index * 160 }
                NumberAnimation { to: 0.35; duration: 320 }
                NumberAnimation { to: 1; duration: 320 }
                PauseAnimation { duration: 480 - thought.index * 160 }
            }
        }
    }
}
