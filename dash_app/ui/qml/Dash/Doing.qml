import QtQuick

// What Dash does right now, in words. When it takes more than two seconds, a ball of dots that names the work joins them.
Item {
    id: root
    property alias text: words.text
    property alias kind: words.kind
    property string doing: "working"
    property bool busy: false
    property bool long_: false        // already known to take a while, or a voice is heard
    property var pal: Theme.c
    property color color: pal.soft
    property color ink: pal.ink
    property real widest: 10000
    readonly property bool ball: busy && doing !== "" && (long_ || slow.past)
    implicitWidth: words.x + words.width
    implicitHeight: 20
    Slow { id: slow; on: root.busy }
    Orb {
        doing: root.doing || "working"; ink: root.ink; on: root.ball
        anchors.verticalCenter: parent.verticalCenter
        opacity: root.ball ? 1 : 0; visible: opacity > 0
        scale: root.ball ? 1 : 0.6
        Behavior on opacity { NumberAnimation { duration: Theme.ms(220) } }
        Behavior on scale { enabled: Theme.motion; Spring {} }
    }
    Status {
        id: words
        pal: root.pal; color: root.color; busy: root.busy
        anchors.verticalCenter: parent.verticalCenter
        x: root.ball ? 28 : 0
        width: Math.min(implicitWidth, root.widest - x)
        Behavior on x { enabled: Theme.motion; Spring {} }
    }
}
