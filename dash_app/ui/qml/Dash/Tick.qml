import QtQuick
import QtQuick.Shapes

// Done. A small seal with a soft edge, like the puff's, pops up, and the tick draws itself on it.
// Without the seal it is only the tick, for a box that has its own ground.
Item {
    id: root
    property bool on: true
    property bool seal: true
    property int size: 20
    property color color: Theme.c.brand
    property color ink: Theme.c.overBrand
    property real drawn: 0           // how much of the tick is there
    property bool ready: false       // what was done before it came into view does not celebrate again
    width: size; height: size
    Accessible.ignored: true
    function show() { if (!on) { draw.stop(); drawn = 0 } else if (ready && Theme.motion) draw.restart(); else drawn = 1 }
    onOnChanged: show()
    Component.onCompleted: { show(); ready = true }
    function celebrate() { if (on && Theme.motion) draw.restart() }
    SequentialAnimation {
        id: draw
        PropertyAction { target: root; property: "drawn"; value: 0 }
        PauseAnimation { duration: root.seal ? 110 : 30 }
        NumberAnimation { target: root; property: "drawn"; to: 1; duration: 300; easing.type: Easing.OutCubic }
    }
    Rectangle {
        // One ring runs outwards while the tick is drawn.
        visible: root.seal && draw.running; anchors.centerIn: parent
        width: root.size * (1 + 0.75 * root.drawn); height: width; radius: width / 2; color: "transparent"
        border { width: 1.5; color: root.color } opacity: 0.55 * (1 - root.drawn)
    }
    Item {
        width: 24; height: 24; transformOrigin: Item.TopLeft; scale: root.size / 24
        Shape {
            visible: root.seal; width: 24; height: 24; preferredRendererType: Shape.CurveRenderer
            scale: root.on ? 1 : 0; rotation: root.on ? 0 : -50
            Behavior on scale { enabled: Theme.motion && root.ready; Spring { lively: true } }
            Behavior on rotation { enabled: Theme.motion && root.ready; Spring { lively: true } }
            ShapePath { strokeColor: "transparent"; fillColor: root.color; PathSvg { path: "M12.00 2.40A3.35 3.35 0 0 1 17.64 4.23A3.35 3.35 0 0 1 21.13 9.03A3.35 3.35 0 0 1 21.13 14.97A3.35 3.35 0 0 1 17.64 19.77A3.35 3.35 0 0 1 12.00 21.60A3.35 3.35 0 0 1 6.36 19.77A3.35 3.35 0 0 1 2.87 14.97A3.35 3.35 0 0 1 2.87 9.03A3.35 3.35 0 0 1 6.36 4.23A3.35 3.35 0 0 1 12.00 2.40Z" } }
        }
        Shape {
            visible: root.drawn > 0; width: 24; height: 24; preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: root.ink; strokeWidth: root.seal ? 2.3 : 3; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                trim.end: root.drawn
                startX: 7.6; startY: 12.4
                PathLine { x: 10.7; y: 15.4 }
                PathLine { x: 16.5; y: 9.2 }
            }
        }
    }
}
