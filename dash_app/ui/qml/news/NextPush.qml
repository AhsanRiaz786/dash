import QtQuick
import QtQuick.Effects
import Dash

// The main button of the cards. A soft light runs round its edge every six seconds.
Item {
    id: root
    property bool last: false
    property bool keyDown: false
    readonly property bool down: mouse.pressed || keyDown
    readonly property color fill: Theme.c.bold ? Theme.c.here : Theme.c.brand
    readonly property color words: Theme.c.bold ? Theme.c.hereInk : Theme.c.overBrand
    signal clicked()
    width: 168; height: 50
    activeFocusOnTab: true
    scale: down ? 0.95 : 1
    Behavior on scale { enabled: Theme.motion; NumberAnimation { duration: root.down ? 110 : 460; easing.type: root.down ? Easing.OutQuad : Easing.OutBack; easing.overshoot: 2.6 } }
    Accessible.role: Accessible.Button
    Accessible.name: last ? "Got it" : "Next"
    Accessible.onPressAction: root.clicked()
    Keys.onPressed: event => { if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter].includes(event.key) && !event.isAutoRepeat) { keyDown = true; event.accepted = true } }
    Keys.onReleased: event => { if (keyDown && !event.isAutoRepeat) { keyDown = false; event.accepted = true; clicked() } }
    FocusRing { target: root; radius: 28 }
    Rectangle { anchors.fill: parent; radius: 25; color: root.fill; Rectangle { anchors.fill: parent; radius: 25; color: "white"; opacity: mouse.containsMouse ? 0.08 : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } } } }
    Item {
        anchors.fill: parent
        layer.enabled: run.running && along > 0
        visible: along > 0 && along < 1
        layer.effect: MultiEffect { maskEnabled: true; maskSource: edge }
        property alias along: light.along
        Image {
            id: light
            property real along: 0
            readonly property point spot: trace.at(along)
            source: "../Dash/glow.svg"; width: 90; height: 90; sourceSize: Qt.size(180, 180)
            x: spot.x - 45; y: spot.y - 45
        }
    }
    QtObject {
        id: trace
        // Once round the pill: top, right end, bottom, left end.
        function at(part) {
            const r = root.height / 2, flat = root.width - 2 * r, half = Math.PI * r, all = 2 * (flat + half)
            let d = part * all
            if (d < flat) return Qt.point(r + d, 0)
            d -= flat; if (d < half) { const a = d / r - Math.PI / 2; return Qt.point(root.width - r + Math.cos(a) * r, r + Math.sin(a) * r) }
            d -= half; if (d < flat) return Qt.point(root.width - r - d, root.height)
            d -= flat; const a = d / r + Math.PI / 2
            return Qt.point(r + Math.cos(a) * r, r + Math.sin(a) * r)
        }
    }
    Item { id: edge; anchors.fill: parent; layer.enabled: true; visible: false; Rectangle { anchors.fill: parent; radius: 25; color: "transparent"; border { width: 2; color: "black" } } }
    NumberAnimation { id: run; target: light; property: "along"; from: 0; to: 1; duration: 1500; easing.type: Easing.InOutSine }
    Timer { interval: 6000; repeat: true; running: Theme.motion && root.visible; onTriggered: run.restart() }
    Item {
        anchors.centerIn: parent; height: 24; width: 84; clip: true
        Column {
            width: parent.width
            y: root.last ? -24 : 0
            Behavior on y { enabled: Theme.motion; Spring {} }
            Repeater {
                model: [["Next", "chevron-right"], ["Got it", "check"]]
                Item {
                    id: face
                    required property var modelData
                    width: 84; height: 24
                    Row { anchors.centerIn: parent; spacing: 7; Txt { text: face.modelData[0]; kind: "heading"; color: root.words; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter } Icon { name: face.modelData[1]; size: 17; color: root.words; anchors.verticalCenter: parent.verticalCenter } }
                }
            }
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
}
