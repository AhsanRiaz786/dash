import QtQuick

// The logo: a dash that opens into a voice and closes again.
Item {
    id: root
    property int size: 28
    property color ink: Theme.c.ink
    property color hot: Theme.c.warm
    property bool shut: false
    readonly property real u: size / 24
    width: size; height: size
    Accessible.ignored: true
    Repeater {
        model: [[1.5, 5, 2.2], [7.9, 2.2, 8], [10.9, 2.2, 15], [13.9, 2.2, 8], [17.5, 5, 2.2]]
        Rectangle {
            required property var modelData
            required property int index
            x: modelData[0] * root.u; width: modelData[1] * root.u
            height: (root.shut ? 2.2 : modelData[2]) * root.u
            y: (root.size - height) / 2
            radius: 1.1 * root.u
            color: index === 2 ? root.hot : root.ink
            Behavior on height { enabled: Theme.motion; SpringAnimation { spring: 4; damping: 0.25; mass: 0.7 } }
        }
    }
}
