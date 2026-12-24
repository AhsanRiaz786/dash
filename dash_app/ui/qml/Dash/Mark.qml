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
        model: [[0.6, 4.6, 3], [6.5, 3, 9], [10.5, 3, 17], [14.5, 3, 9], [18.8, 4.6, 3]]
        Rectangle {
            required property var modelData
            required property int index
            x: modelData[0] * root.u; width: modelData[1] * root.u
            height: (root.shut ? 3 : modelData[2]) * root.u
            y: (root.size - height) / 2
            radius: 1.5 * root.u
            color: index === 2 ? root.hot : root.ink
            Behavior on height { enabled: Theme.motion; SpringAnimation { spring: 4; damping: 0.25; mass: 0.7 } }
        }
    }
}
