import QtQuick
import QtQuick.Shapes

// Dash itself, in conversation: it asks, the person answers beside it, and both stay readable as a chat.
// With room it stands in a panel of its own. In a small window only its newest words stand next to it.
Item {
    id: root
    property var talk: []                // for every step { ask, more, mine }
    property int at: 0
    property bool wide: true
    property bool tight: false           // little height
    property string mood: "idle"
    property real level: 0
    property bool looks: true
    property string reply: ""            // what it says to something that just happened
    readonly property var now: talk[at] ?? ({ ask: "" })
    readonly property bool talking: wide ? newest?.talking ?? false : small.talking
    readonly property real tall: small.height      // of the words in a small window
    property Item newest: null
    property string moment: ""           // a short reaction before it settles again
    signal back(int step)

    function react(how, words) { moment = how; if (words) reply = words; settle.restart() }
    function dash() { puff.dash() }
    onAtChanged: { moment = ""; reply = ""; puff.dash() }
    Timer { id: settle; interval: 2600; onTriggered: root.moment = "" }

    Pane {
        id: room
        visible: root.wide
        anchors.fill: parent; radius: 26
        color: Theme.c.glass ? Theme.c.panel : Theme.c.tray
        Shape {
            // The lamp over it.
            anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: 130; centerY: room.height - 110; focalX: centerX; focalY: centerY; centerRadius: 290
                    GradientStop { position: 0; color: Qt.alpha(Theme.c.warm, Theme.c.dark ? 0.26 : 0.24) }
                    GradientStop { position: 0.55; color: Qt.alpha(Theme.c.warm, 0.07) }
                    GradientStop { position: 1; color: Qt.alpha(Theme.c.warm, 0) }
                }
                PathRectangle { x: 1; y: 1; width: room.width - 2; height: room.height - 2; radius: 25 }
            }
        }
    }
    Scroll {
        id: page
        visible: root.wide
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: puff.top; topMargin: Theme.c.festive ? 58 : 12; bottomMargin: 2 }
        side: 20; lead: 10; most: 460; ground: room.color; crisp: Theme.c.glass
        Item { width: 1; height: Math.max(0, page.height - lines.implicitHeight - 38) }      // few words stand near the one who says them
        Column {
            id: lines
            width: parent.width; spacing: 10
            Repeater {
                model: root.talk.length
                Column {
                    id: turn
                    required property int index
                    readonly property var what: root.talk[index]
                    readonly property bool here: index === root.at
                    visible: index <= root.at
                    width: lines.width; spacing: 10
                    opacity: here ? 1 : index === root.at - 1 ? 0.94 : 0.86
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(260) } }
                    onHereChanged: if (here) { ask.say(); root.newest = ask; page.reveal(turn) }
                    Component.onCompleted: if (here) { root.newest = ask; page.reveal(turn) }
                    Saying { id: ask; widest: turn.width - 16; text: turn.what.ask; more: turn.here ? turn.what.more ?? "" : ""; loud: turn.here; live: turn.here }
                    Saying {
                        id: reply
                        visible: turn.here && text !== ""; widest: turn.width - 16; live: true; text: turn.here ? root.reply : ""
                        onTextChanged: if (text) { root.newest = reply; page.reveal(turn) }
                    }
                    Saying { anchors.right: parent.right; visible: !turn.here && text !== ""; mine: true; widest: turn.width - 60; text: turn.what.mine ?? ""; onPressed: root.back(turn.index) }
                }
            }
        }
    }
    Shape {
        // Its shadow on the ground, smaller while it is in the air.
        id: ground
        readonly property real near: 1 + Math.max(-0.4, Math.min(0.1, puff.air / puff.size * 2))
        width: puff.size * 0.84; height: width * 0.2
        x: puff.x + puff.size * 0.585 - width / 2; y: puff.y + puff.size * 0.885 - height / 2
        scale: near; opacity: 0.4 + 0.6 * near
        ShapePath {
            strokeColor: "transparent"
            fillGradient: RadialGradient {
                centerX: ground.width / 2; centerY: ground.width / 2; focalX: centerX; focalY: centerY; centerRadius: ground.width / 2
                GradientStop { position: 0; color: Theme.c.dark ? "#B3000000" : "#5C5A1C04" }
                GradientStop { position: 0.6; color: Theme.c.dark ? "#4D000000" : "#1F5A1C04" }
                GradientStop { position: 1; color: "#00000000" }
            }
            PathAngleArc { centerX: ground.width / 2; centerY: ground.width / 2; radiusX: ground.width / 2; radiusY: radiusX; startAngle: 0; sweepAngle: 360 }
        }
        transform: Scale { yScale: 0.2 }
    }
    Puff {
        id: puff
        lit: true; looks: root.looks; level: root.level
        size: root.wide ? (root.tight ? 118 : 164) : root.tight ? 74 : 92
        x: root.wide ? 18 : 0; y: root.wide ? root.height - size - 14 : Math.max(0, (root.height - size) / 2)
        mode: root.moment || (root.talking && root.mood === "idle" ? "answering" : root.mood)
    }
    Saying {
        id: small
        visible: !root.wide
        x: puff.size + 12; y: Math.max(0, (root.height - height) / 2)
        widest: root.width - x; loud: true; live: true
        text: root.reply || root.now.ask; more: root.reply ? "" : root.now.more ?? ""
    }
}
