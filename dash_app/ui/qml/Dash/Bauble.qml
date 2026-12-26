import QtQuick

// A small gold ball on a thread, only in the festive theme. It swings when something new arrives, then hangs still.
Item {
    id: root
    property real reach: 30              // how long the thread is
    property int size: 16
    visible: Theme.c.festive
    width: size; height: reach + size
    Accessible.ignored: true
    function swing(push) { if (!visible || !Theme.motion) return; still.stop(); turn.angle = push ?? 13; still.start() }
    Component.onCompleted: swing()
    onVisibleChanged: swing()
    SpringAnimation { id: still; target: turn; property: "angle"; to: 0; spring: 1.5; damping: 0.075; mass: 1; epsilon: 0.05 }
    transform: Rotation { id: turn; origin { x: root.width / 2; y: 0 } }
    Rectangle { x: (parent.width - width) / 2; width: 1.4; height: root.reach; color: Qt.alpha(Theme.c.dot, 0.5); antialiasing: true }
    Rectangle { x: (parent.width - width) / 2; y: root.reach - 2; width: root.size * 0.36; height: 5; radius: 1.5; color: Qt.darker(Theme.c.dot, 1.25) }
    Rectangle {
        y: root.reach + 1; width: root.size; height: root.size; radius: width / 2; color: Theme.c.dot; antialiasing: true
        Rectangle { x: parent.width * 0.22; y: x; width: parent.width * 0.26; height: width; radius: width / 2; color: "#FFFFFF"; opacity: 0.55 }
    }
}
