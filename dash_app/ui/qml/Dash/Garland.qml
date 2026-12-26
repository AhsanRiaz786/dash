import QtQuick
import QtQuick.Shapes

// A string of small lights along the top of a dark card, only in the festive theme.
// They come on one after the other, rest, and grow brighter with a voice.
Item {
    id: root
    property real level: 0
    property bool on: false              // a voice is being listened to
    readonly property int count: Math.max(3, Math.round(width / 96))
    readonly property real step: width / count
    readonly property real sag: 13
    property int lit: 0
    visible: Theme.c.festive
    height: sag + 12
    Accessible.ignored: true
    function wake() { if (!visible) return; if (!Theme.motion) { lit = count; return } lit = 0; one.restart() }
    Component.onCompleted: wake()
    onVisibleChanged: wake()
    onCountChanged: if (lit) lit = count
    Timer { id: one; interval: 90; repeat: true; onTriggered: { root.lit++; if (root.lit >= root.count) stop() } }
    Repeater {
        model: root.visible ? root.count : 0
        Item {
            id: part
            required property int index
            x: index * root.step; width: root.step; height: root.height
            Shape {
                anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                ShapePath { strokeColor: Theme.c.heroLine; strokeWidth: 1.4; fillColor: "transparent"; startX: 0; startY: 0; PathQuad { x: part.width; y: 0; controlX: part.width / 2; controlY: root.sag * 2 } }
            }
            Rectangle {
                // Every light follows the voice a little differently.
                readonly property real call: root.on ? 0.42 + 0.58 * Math.min(1, root.level * (0.8 + 0.5 * Math.abs(Math.sin(part.index * 2.1)))) : 0.78
                x: (parent.width - width) / 2; y: root.sag - 1; width: 7; height: 9; radius: 3.5
                color: Theme.c.dot; opacity: part.index < root.lit ? call : 0.2; antialiasing: true
                scale: part.index < root.lit ? 1 : 0.7
                Behavior on opacity { NumberAnimation { duration: Theme.ms(root.on ? 110 : 420); easing.type: Easing.OutCubic } }
                Behavior on scale { enabled: Theme.motion; Spring { lively: true } }
            }
        }
    }
}
