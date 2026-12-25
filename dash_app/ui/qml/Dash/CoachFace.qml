import QtQuick

// The coach in Practice: two eyes and the dash for a mouth. It looks at the pointer,
// opens its mouth line when it hears you, looks up while it reads, and rests when idle.
Item {
    id: root
    property string mode: "idle"      // idle, listening, working, pleased, asleep
    property real level: 0
    property int size: 56
    property color plate: "#2A2421"
    property color ink: "#F5F0EC"
    readonly property real u: size / 56
    property real lid: 1
    property point look: Qt.point(0, 0)
    width: size; height: size
    Accessible.ignored: true

    function blink() { if (Theme.motion && mode !== "asleep") blinking.restart() }
    onModeChanged: blink()
    HoverHandler {
        // Follows the pointer over the card it sits on.
        parent: root.parent
        onPointChanged: { const p = root.mapFromItem(parent, point.position.x, point.position.y); root.look = Qt.point(Math.max(-1, Math.min(1, (p.x - root.size / 2) / 220)), Math.max(-1, Math.min(1, (p.y - root.size / 2) / 160))) }
        onHoveredChanged: { if (!hovered) root.look = Qt.point(0, 0); else root.blink() }
    }
    SequentialAnimation {
        id: blinking
        NumberAnimation { target: root; property: "lid"; to: 0.08; duration: 70 }
        NumberAnimation { target: root; property: "lid"; to: 1; duration: 150; easing.type: Easing.OutBack }
    }
    Rectangle {
        anchors.fill: parent; radius: 18 * root.u
        color: root.plate
        border { width: 1; color: Qt.lighter(root.plate, 1.5) }
        scale: root.mode === "pleased" ? 1.04 : 1
        Behavior on scale { enabled: Theme.motion; SpringAnimation { spring: 4; damping: 0.22 } }
    }
    Item {
        id: features
        width: root.size; height: root.size
        x: (root.mode === "working" ? 0 : root.look.x * 4) * root.u
        y: (root.mode === "working" ? -3 : root.look.y * 3) * root.u
        Behavior on x { enabled: Theme.motion; SpringAnimation { spring: 3; damping: 0.4 } }
        Behavior on y { enabled: Theme.motion; SpringAnimation { spring: 3; damping: 0.4 } }
        Repeater {
            model: 2
            Rectangle {
                required property int index
                width: 6 * root.u
                height: (root.mode === "asleep" ? 2.4 : root.mode === "pleased" ? 7 : root.mode === "listening" ? 13 : 11) * root.u * root.lid
                radius: width / 2
                x: (index ? 34 : 16) * root.u; y: 22 * root.u - height / 2
                color: root.ink
                Behavior on height { enabled: Theme.motion && !blinking.running; SpringAnimation { spring: 5; damping: 0.35 } }
            }
        }
        Repeater {
            // Nine short pieces that overlap: one line, one smile, or five bars that follow a voice.
            model: 9
            Rectangle {
                required property int index
                readonly property bool open: root.mode === "listening"
                readonly property real turn: root.mode === "pleased" ? (index - 4) * 11.5 : 0
                readonly property real bend: turn * Math.PI / 180
                opacity: open && index % 2 ? 0 : 1
                width: (open ? 2.8 : 5) * root.u
                height: (open ? 3 + 15 * Math.min(1, root.level * [0.5, 0, 0.85, 0, 1.1, 0, 0.8, 0, 0.45][index]) : 3) * root.u
                radius: 1.5 * root.u
                x: (28 + (turn ? 12.6 * Math.sin(bend) : (index - 4) * 2.3)) * root.u - width / 2
                y: (39 + (root.mode === "pleased" ? 1 - 12.6 * (1 - Math.cos(bend)) : 0)) * root.u - height / 2
                rotation: -turn
                antialiasing: true
                color: "#FF6A2B"
                Behavior on rotation { NumberAnimation { duration: Theme.ms(240) } }
                Behavior on height { NumberAnimation { duration: Theme.ms(70) } }
                Behavior on width { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } }
                Behavior on y { enabled: Theme.motion; SpringAnimation { spring: 5; damping: 0.35 } }
            }
        }
    }
}
