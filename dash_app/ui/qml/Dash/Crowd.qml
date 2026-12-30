import QtQuick

// Solid speech bubbles that float round the puff: everything that is said in a call.
// They sway, lean away from the pointer, and are drawn into the puff when it begins to listen.
// Left alone for a while they come to rest, so an open window costs nothing.
Item {
    id: root
    property point middle: Qt.point(width / 2, height / 2)      // where the puff sits
    property bool drawn: false
    property real big: 1
    property real aside: 0            // how far those on the right step back for the words
    // Where each one floats, as a part of the width and height, its size, and how near it is.
    property var places: [
        { x: 0.0, y: 0.30, size: 104, near: 1.0 }, { x: 0.105, y: 0.97, size: 96, near: 0.7 }, { x: 1.0, y: 0.31, size: 112, near: 0.9 },
        { x: 0.665, y: 0.0, size: 66, near: 0.35 }, { x: 0.995, y: 0.75, size: 104, near: 1.0 }, { x: 0.80, y: 1.03, size: 84, near: 0.5 },
        { x: 0.365, y: 1.0, size: 70, near: 0.55 }, { x: 0.345, y: 0.03, size: 58, near: 0.3 }]
    readonly property bool waits: Window.window?.covered ?? false      // the opening still hides it
    property real time: 0
    property real pace: 1             // 1 is floating, 0 is at rest
    property real lookX: 0
    property real lookY: 0
    readonly property bool moves: Theme.motion && visible && (Window.window?.active ?? false)
    readonly property string set: Theme.c.festive ? "festive" : "usual"
    signal swallowed()
    Accessible.ignored: true

    FrameAnimation {
        running: root.moves && (!root.drawn && root.pace > 0 || hold.running)
        onTriggered: {
            const step = Math.min(0.05, frameTime), ease = 1 - Math.exp(-step * 5)
            root.time += step * root.pace
            root.lookX += ((over.hovered ? over.point.position.x / Math.max(1, root.width) - 0.5 : 0) - root.lookX) * ease
            root.lookY += ((over.hovered ? over.point.position.y / Math.max(1, root.height) - 0.5 : 0) - root.lookY) * ease
        }
    }
    HoverHandler { id: over; onPointChanged: root.wake(); onHoveredChanged: root.wake() }
    Behavior on pace { NumberAnimation { duration: 1600; easing.type: Easing.InOutSine } }
    Timer { id: tired; interval: 14000; running: root.moves; onTriggered: root.pace = 0 }
    onMovesChanged: if (moves) wake()
    function wake() { pace = 1; tired.restart() }
    Timer { id: hold; interval: 900 }
    onDrawnChanged: { wake(); hold.restart(); if (drawn && Theme.motion) gulp.restart() }
    Timer { id: gulp; interval: 430; onTriggered: root.swallowed() }

    Repeater {
        model: root.places
        Image {
            id: one
            required property var modelData
            required property int index
            readonly property real side: modelData.size * root.big
            readonly property real beat: root.time * (0.42 + index % 3 * 0.09) + index * 2.1
            property real inside: root.drawn ? 1 : 0        // 0 is at its place, 1 is in the puff
            property real here: Theme.motion ? 0 : 1        // it comes in from beyond the edge
            readonly property real homeX: modelData.x * root.width + (modelData.x > 0.9 ? root.aside : 0) + Math.sin(beat) * 7 * modelData.near - root.lookX * 34 * modelData.near
            readonly property real homeY: modelData.y * root.height + Math.cos(beat * 1.23) * 8 * modelData.near - root.lookY * 26 * modelData.near
            readonly property real far: 1 + (1 - here) * 0.9
            readonly property real startX: root.middle.x + (homeX - root.middle.x) * far
            readonly property real startY: root.middle.y + (homeY - root.middle.y) * far
            // On its way in it swings a little to one side.
            readonly property real swing: Math.sin(inside * Math.PI) * (index % 2 ? 46 : -46)
            width: side; height: side
            x: startX + (root.middle.x - startX) * inside - side / 2 + swing * 0.4
            y: startY + (root.middle.y - startY) * inside - side / 2 + swing
            scale: (1 - 0.86 * inside) * (0.6 + 0.4 * here)
            opacity: Math.min(1, here * 2) * (1 - Math.max(0, inside - 0.82) / 0.18)
            visible: opacity > 0
            source: "../../../assets/shapes/" + root.set + "-" + index % 6 + ".png"
            mipmap: true; smooth: true; asynchronous: true
            transform: [
                Rotation { origin { x: one.side / 2; y: one.side / 2 } axis { x: 0; y: 1; z: 0 } angle: Math.sin(one.beat * 0.9) * 16 + root.lookX * 30 },
                Rotation { origin { x: one.side / 2; y: one.side / 2 } angle: Math.sin(one.beat * 0.7 + 1) * 7 + one.inside * 120 }
            ]
            Behavior on inside { enabled: Theme.motion; SequentialAnimation { PauseAnimation { duration: one.index * 34 } NumberAnimation { duration: 460; easing.type: root.drawn ? Easing.InCubic : Easing.OutBack } } }
            SequentialAnimation on here { running: Theme.motion && !root.waits; PauseAnimation { duration: 80 + one.index * 55 } NumberAnimation { to: 1; duration: 900; easing { type: Easing.OutBack; overshoot: 1.1 } } }
        }
    }
}
