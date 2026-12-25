import QtQuick

// The dash: a still line when it is quiet, a row of bars when it hears a voice.
Item {
    id: root
    property real level: 0
    property bool open: false         // listening
    property bool busy: false         // working on an answer
    property int bars: 25
    property color ink: Theme.c.brand
    property color hot: Theme.c.warm
    property real thick: 3
    readonly property int middle: (bars - 1) / 2
    property var past: []

    implicitWidth: bars * thick * 2.4
    implicitHeight: 48
    Accessible.ignored: true

    onLevelChanged: {
        const next = [level, ...past]
        next.length = Math.min(next.length, middle + 1)
        past = next
    }
    onOpenChanged: if (!open) past = []

    Rectangle {
        // At rest it is one line, without the seams between the bars.
        readonly property bool still: !root.open && !root.busy
        width: parent.width; height: root.thick; radius: height / 2
        y: (root.height - height) / 2
        color: root.ink
        opacity: still ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } }
    }
    Repeater {
        model: root.bars
        Rectangle {
            id: bar
            required property int index
            readonly property int far: Math.abs(index - root.middle)
            readonly property real cell: root.width / root.bars
            // Sound starts in the middle and travels outwards, getting smaller.
            readonly property real loud: (root.past[far] ?? 0) * (1 - 0.62 * far / (root.middle + 1)) * (0.72 + 0.28 * Math.sin(index * 2.3))
            property real wave: 0
            width: root.open || root.busy ? root.thick : cell + root.thick
            height: Math.max(root.thick, root.height * Math.max(loud, wave * 0.42))
            x: Math.max(0, Math.min(root.width - width, index * cell + (cell - width) / 2))
            y: (root.height - height) / 2
            radius: root.thick / 2
            color: far <= 1 && root.open && loud > 0.06 ? root.hot : root.ink
            opacity: root.open || root.busy ? 1 - 0.55 * far / (root.middle + 1) : 0
            Behavior on width { enabled: Theme.motion; NumberAnimation { duration: 320; easing.type: Easing.OutBack } }
            Behavior on height { enabled: Theme.motion && !root.busy; NumberAnimation { duration: 80 } }
            Behavior on opacity { NumberAnimation { duration: Theme.ms(300) } }
            Behavior on color { ColorAnimation { duration: Theme.ms(200) } }
            SequentialAnimation {
                running: root.busy && root.visible && Theme.motion
                loops: Animation.Infinite
                onStopped: bar.wave = 0
                PauseAnimation { duration: bar.index * 26 }
                NumberAnimation { target: bar; property: "wave"; to: 1; duration: 230; easing.type: Easing.OutCubic }
                NumberAnimation { target: bar; property: "wave"; to: 0; duration: 380; easing.type: Easing.InOutCubic }
                PauseAnimation { duration: (root.bars - bar.index) * 26 + 120 }
            }
        }
    }
}
